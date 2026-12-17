"""Source passages for dated answers, with the original offsets for verification."""

import re
from dataclasses import dataclass, field
from datetime import date

from pasalkini.answer.context import Library, merge_periods
from pasalkini.answer.verify import Passage, body_of, shown
from pasalkini.temporal.corpus import DatedChunk


@dataclass
class RuleAnswer:
    text: str
    evidence: list[Passage]
    later: list[Passage] = field(default_factory=list)


def lines(chunk: DatedChunk, *parts: str) -> Passage | None:
    """Quote complete lines containing the required phrases, with their original offsets."""
    body = body_of(chunk)
    spans = []
    for part in parts:
        match = re.search(r"^.*" + re.escape(part) + r".*$", body, re.I | re.M)
        if not match:
            return None
        if match.span() not in spans:
            spans.append(match.span())
    spans.sort()
    return Passage(chunk, shown(body, spans), spans)


def current(library: Library, provision: str, day: date) -> DatedChunk | None:
    for chunk in library.versions(provision, day, history=False):
        if chunk.status != "repealed":
            return merge_periods(library.periods(chunk, day))
    return None
