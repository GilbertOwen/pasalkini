"""Plain words for people with no legal background: full names of laws instead of codes, and
explanations of the legal words an answer contains (ui/glossary.yaml)."""

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import yaml

from pasalkini.sources import Kind, load_manifest

GLOSSARY_PATH = Path(__file__).parent / "glossary.yaml"
MAX_TERMS = 6  # more than this and the box stops being read

# Laws outside the manifest: they are in PasalKini only because Cipta Kerja changed some of their
# articles, so the manifest has no title for them. Titles as UU 11/2020 and Perppu 2/2022 cite
# them.
OTHER_TITLES = {
    "uu-18-2017": "Pelindungan Pekerja Migran Indonesia",
    "uu-24-2011": "Badan Penyelenggara Jaminan Sosial",
    "uu-40-2004": "Sistem Jaminan Sosial Nasional",
}

KIND_NAMES = {
    Kind.UU: "Undang-Undang",
    Kind.PERPPU: "Peraturan Pemerintah Pengganti Undang-Undang",
    Kind.PP: "Peraturan Pemerintah",
    Kind.PERMEN: "Peraturan Menteri Ketenagakerjaan",
}


@dataclass(frozen=True)
class Term:
    term: str
    plain: str
    basis: str | None
    patterns: tuple[re.Pattern, ...]
    structure: bool = False  # about how laws are built (pasal, ayat, UU), not the situation


@cache
def glossary() -> tuple[Term, ...]:
    data = yaml.safe_load(GLOSSARY_PATH.read_text(encoding="utf-8"))
    return tuple(
        Term(
            t["term"],
            " ".join(t["plain"].split()),
            t.get("basis"),
            tuple(map(re.compile, t["match"])),
            t.get("kind") == "structure",
        )
        for t in data["terms"]
    )


def terms_in(*texts: str) -> list[Term]:
    """The glossary terms that appear in the texts: words about the reader's situation first,
    then words about how laws are built, each in the order they first appear."""
    joined = "\n".join(t for t in texts if t)
    found = []
    for term in glossary():
        positions = [m.start() for p in term.patterns if (m := p.search(joined))]
        if positions:
            found.append(((term.structure, min(positions)), term))
    return [term for _, term in sorted(found, key=lambda pair: pair[0])][:MAX_TERMS]


@cache
def full_names() -> dict[str, str]:
    """'uu-27-2026' → 'Undang-Undang Nomor 27 Tahun 2026 tentang Pelindungan Ketenagakerjaan'."""
    names = {}
    for i in load_manifest().instruments:
        if not i.number:
            continue
        if i.kind is Kind.PUTUSAN_MK:
            names[i.id] = f"Putusan Mahkamah Konstitusi Nomor {i.number}"
        else:
            names[i.id] = f"{KIND_NAMES[i.kind]} Nomor {i.number} Tahun {i.year} tentang {i.title}"
    return names


def short_names() -> dict[str, str]:
    """'uu-27-2026' → 'UU 27/2026', for saying which law amended an article."""
    return {
        i.id: (
            f"Putusan MK {i.number}"
            if i.kind is Kind.PUTUSAN_MK
            else f"{i.kind.value} {i.number}/{i.year}"
        )
        .replace("PERPPU", "Perppu")
        .replace("PERMEN", "Permenaker")
        for i in load_manifest().instruments
        if i.number
    }


def law_name(instrument_id: str) -> str:
    match = re.fullmatch(r"(uu|pp)-(\d+)-(\d{4})", instrument_id)
    fallback = (
        f"{'Undang-Undang' if match.group(1) == 'uu' else 'Peraturan Pemerintah'} Nomor "
        f"{match.group(2)} Tahun {match.group(3)}"
        if match
        else instrument_id
    )
    if instrument_id in OTHER_TITLES:
        fallback += f" tentang {OTHER_TITLES[instrument_id]}"
    return full_names().get(instrument_id, fallback)


def source_name(provision_id: str, source_id: str) -> str:
    """Where a quote comes from, in words: 'Pasal 82 Undang-Undang Nomor 27 Tahun 2026 tentang
    Pelindungan Ketenagakerjaan', and for a wording an amending law gave, which law that was."""
    instrument, _, part = provision_id.partition("/")
    if part.startswith("amar-"):
        return f"{law_name(instrument)}, amar putusan nomor {part.removeprefix('amar-')}"
    label = "Pasal " + part.removeprefix("pasal-").upper()
    name = f"{label} {law_name(instrument)}"
    amended_by = source_id.split("/")[0]
    if amended_by != instrument and not source_id.startswith(provision_id):
        name += f", dengan bunyi dari {short_names().get(amended_by, amended_by)}"
    return name
