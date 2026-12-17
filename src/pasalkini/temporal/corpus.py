"""Chunks for date-aware retrieval: one per article version, plus one per MK ruling point.

Each chunk carries the dates it applied, so retrieval can keep only what applied on a date.
The chunk's source_id is where its wording was published, the same IDs the evaluation labels use.
"""

import json
import re
from collections import defaultdict
from dataclasses import dataclass, field, replace
from datetime import date

from pasalkini.corpus import Chunk, short_name
from pasalkini.ingest.models import ParsedDocument
from pasalkini.paths import PROCESSED_DIR
from pasalkini.sources import Kind, load_manifest
from pasalkini.temporal.model import Version, removal_word
from pasalkini.temporal.query import format_date, validity
from pasalkini.temporal.rulings import abbreviate
from pasalkini.temporal.store import load_versions

MAX_NOTE_CHARS = 700  # the longest ruling point is 630 characters once its citations are short
NOTES_HEADING = "\n\nCatatan:\n"  # between a version's text and its notes


@dataclass(frozen=True)
class DatedChunk(Chunk):
    provision_id: str
    status: str  # in_force | conditional | repealed
    valid_from: date
    valid_to: date | None  # exclusive; None: still applies
    rulings: tuple[str, ...] = ()  # MK ruling points that condition this version
    # Set on an ayat-level piece of a long version: the whole version it was cut from. Search
    # runs over the pieces; what is returned and shown is always the parent.
    parent: "DatedChunk | None" = field(default=None, compare=False, repr=False)

    def valid_on(self, day: date) -> bool:
        return self.valid_from <= day and (self.valid_to is None or day < self.valid_to)


def instrument_name(instrument_id: str, names: dict[str, str]) -> str:
    """'UU 13/2003'; laws outside the manifest (e.g. uu-40-2004) are named from their id."""
    if instrument_id in names:
        return names[instrument_id]
    match = re.fullmatch(r"(uu|pp)-(\d+)-(\d{4})", instrument_id)
    return f"{match.group(1).upper()} {match.group(2)}/{match.group(3)}" if match else instrument_id


def version_chunk(version: Version, names: dict[str, str]) -> DatedChunk:
    status = {
        "conditional": "; bersyarat",
        "repealed": f"; {removal_word(version.text)}",  # dihapus, dicabut, tidak berlaku lagi
    }.get(version.status, "")
    name = instrument_name(version.instrument_id, names)
    title = f"{name} {version.label} ({validity(version)}{status})"
    # Rulings and status changes are shown with the text; deletion instructions are not needed.
    # A ruling point is mostly citation (the law's full title and gazette numbers); written out,
    # the part that says what the Court decided fell past the length limit.
    notes = [abbreviate(n) if "/amar-" in n else n for n in version.notes if n.startswith("[")]
    text = version.text
    if notes:
        shown = [n if len(n) <= MAX_NOTE_CHARS else n[:MAX_NOTE_CHARS] + " …" for n in notes]
        text += NOTES_HEADING + "\n".join(shown)
    return DatedChunk(
        source_id=version.source_id,
        instrument_id=version.instrument_id,
        title=title,
        text=text,
        page=0,
        provision_id=version.provision_id,
        status=version.status,
        valid_from=version.valid_from,
        valid_to=version.valid_to,
        rulings=tuple(version.rulings),
    )


def ruling_ends(versions: list[Version]) -> dict[str, date]:
    """The day each MK ruling point stops mattering: when every article it ruled on has stopped
    applying (UU 13/2003 revoked on 28 Oktober 2026 takes MK 168's rulings on it along). A point
    that ruled on no article in the model, or on one that still applies, is not in the result."""
    by_provision: dict[str, list[Version]] = defaultdict(list)
    for version in versions:
        by_provision[version.provision_id].append(version)
    stops: dict[str, date | None] = {}
    for provision_id, history in by_provision.items():
        ordered = sorted(history, key=lambda v: v.valid_from)
        if ordered[-1].status != "repealed":
            stops[provision_id] = ordered[-1].valid_to
            continue
        # Gone since the first of the deletions at the end: Pasal 164 was deleted by UU 11/2020
        # and deleted again by Perppu 2/2022.
        first = len(ordered) - 1
        while first > 0 and ordered[first - 1].status == "repealed":
            first -= 1
        stops[provision_id] = ordered[first].valid_from
    ruled: dict[str, set[str]] = defaultdict(set)
    for version in versions:
        for point in version.rulings:
            if "/amar-" in point:
                ruled[point].add(version.provision_id)
    ends = {}
    for point, provisions in ruled.items():
        days = [stops[p] for p in provisions]
        if days and all(days):
            ends[point] = max(days)
    return ends


def ruling_chunks(names: dict[str, str], ends: dict[str, date] | None = None) -> list[DatedChunk]:
    ends = ends or {}
    chunks = []
    for instrument in load_manifest().instruments:
        path = PROCESSED_DIR / f"{instrument.id}.json"
        if instrument.kind is not Kind.PUTUSAN_MK or instrument.in_force_on is None:
            continue
        if not path.exists():
            continue
        doc = ParsedDocument.model_validate(json.loads(path.read_text(encoding="utf-8")))
        for point in doc.amar:
            source_id = f"{instrument.id}/amar-{point.number}"
            spoken = format_date(instrument.in_force_on)
            title = f"{names[instrument.id]} amar {point.number} (diucapkan {spoken})"
            chunks.append(
                DatedChunk(
                    source_id=source_id,
                    instrument_id=instrument.id,
                    title=title,
                    text=point.text,
                    page=0,
                    provision_id=source_id,
                    status="in_force",
                    valid_from=instrument.in_force_on,
                    valid_to=ends.get(source_id),
                )
            )
    return chunks


AYAT_START = re.compile(r"^\((\d+[a-z]?)\) ", re.MULTILINE)
SPLIT_OVER = 1500  # versions longer than this are cut into pieces
PIECE_CHARS = 1200  # a piece takes ayat while it stays within this (one ayat may exceed it)


def ayat_pieces(chunk: DatedChunk) -> list[DatedChunk]:
    """The ayat-level pieces of a long version, each pointing back to the whole version.

    A short version (or one without numbered ayat) is returned as it is. A long article such as
    the severance table (Pasal 156) is one chunk whose many words dilute every question about
    any one ayat.
    """
    starts = [m.start() for m in AYAT_START.finditer(chunk.text)]
    if len(chunk.text) <= SPLIT_OVER or len(starts) < 2:
        return [chunk]
    bounds = [*starts, len(chunk.text)]
    ayat = [
        (AYAT_START.match(chunk.text[a:b]).group(1), chunk.text[a:b].strip())
        for a, b in zip(bounds, bounds[1:], strict=False)
    ]
    groups: list[list[tuple[str, str]]] = [[]]
    for item in ayat:
        if groups[-1] and sum(len(t) for _, t in groups[-1]) + len(item[1]) > PIECE_CHARS:
            groups.append([])
        groups[-1].append(item)
    pieces = []
    for group in groups:
        label = f"ayat ({group[0][0]})" + (f"-({group[-1][0]})" if len(group) > 1 else "")
        title = re.sub(r" \((berlaku|diucapkan)", f" {label} (\\1", chunk.title, count=1)
        pieces.append(
            replace(chunk, title=title, text="\n".join(t for _, t in group), parent=chunk)
        )
    return pieces


def load_dated_corpus(ayat_level: bool = False) -> list[DatedChunk]:
    names = {i.id: short_name(i) for i in load_manifest().instruments if i.number}
    versions = load_versions()
    chunks = [version_chunk(v, names) for v in versions]
    chunks += ruling_chunks(names, ruling_ends(versions))
    if not ayat_level:
        return chunks
    return [piece for chunk in chunks for piece in ayat_pieces(chunk)]
