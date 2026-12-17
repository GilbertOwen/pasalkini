"""The dates PasalKini can answer for.

A law in the manifest that is not 'active' (pending or staged) and has a start date took effect
but is not in the corpus yet. From that day on, every answer would rest on law that may have
been replaced, so PasalKini declines instead of answering from the old text.
"""

from dataclasses import dataclass
from datetime import date

from pasalkini.sources import Kind, Manifest
from pasalkini.temporal.query import format_date

KIND_WORDS = {Kind.UU: "UU", Kind.PERPPU: "Perppu", Kind.PP: "PP", Kind.PERMEN: "Permenaker"}


@dataclass(frozen=True)
class Gap:
    starts: date  # the first day PasalKini cannot answer for
    law: str  # 'UU 27/2026 tentang Pelindungan Ketenagakerjaan'

    def covers(self, day: date) -> bool:
        return day >= self.starts

    def answer(self, day: date) -> str:
        """For Tanya: why there is no answer for the day."""
        return (
            f"PasalKini belum dapat menjawab untuk {format_date(day)}. Sejak "
            f"{format_date(self.starts)} berlaku {self.law}, dan peraturan itu belum ada dalam "
            "sumber PasalKini, sehingga jawaban menurut aturan lama bisa keliru. Pilih tanggal "
            f"sebelum {format_date(self.starts)} untuk aturan yang berlaku saat itu."
        )

    def reason(self) -> str:
        """For the calculator, after 'Tidak dapat dihitung: '."""
        return (
            f"sejak {format_date(self.starts)} berlaku {self.law}, yang belum ada dalam sumber "
            "PasalKini, jadi aturan yang dipakai kalkulator ini mungkin sudah tidak berlaku. "
            f"Pilih tanggal sebelum {format_date(self.starts)}"
        )

    def note(self) -> str:
        """For screens that still show the old text for the day (Konsolidasi, an article)."""
        return (
            f"Perhatian: sejak {format_date(self.starts)} berlaku {self.law}, yang belum ada "
            "dalam sumber PasalKini. Bunyi di bawah ini mungkin sudah dicabut atau diganti pada "
            "tanggal itu."
        )


def coverage_gap(manifest: Manifest) -> Gap | None:
    """The earliest law that took effect without being in the corpus, or None."""
    pending = [i for i in manifest.instruments if i.status != "active" and i.in_force_on]
    if not pending:
        return None
    first = min(pending, key=lambda i: i.in_force_on)
    kind = KIND_WORDS.get(first.kind, first.kind.value)
    return Gap(first.in_force_on, f"{kind} {first.number}/{first.year} tentang {first.title}")
