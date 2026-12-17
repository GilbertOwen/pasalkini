"""Local regression probes for the dated answers, independent of Ollama's grades.

Run with the parsed corpus: uv run pytest -q evals/datasets/test_answer_boundaries.py
"""

from datetime import date

import pytest

from pasalkini.answer.context import Library
from pasalkini.answer.rules import dated_answer
from pasalkini.answer.understand import TAX_RATE, Understanding
from pasalkini.answer.verify import body_of, shown
from pasalkini.retrieve.hybrid import hybrid_keywords
from pasalkini.temporal.corpus import load_dated_corpus

TODAY = date(2026, 12, 17)
LIMIT = "Berapa batas total tahun kontrak kerja baru termasuk perpanjangannya?"
LEAVE = "Setelah enam tahun bekerja, wajib dapat cuti panjang?"
JKP = "Apakah saya mendapat JKP jika di-PHK?"
EXPIRY = "Kontrak habis, apakah ada uang kompensasi?"


@pytest.fixture(scope="module")
def library():
    return Library(load_dated_corpus())


def answer(library, question, day, intent="jelaskan"):
    u = Understanding(intent, date.fromisoformat(day), "pemilih_tanggal", [])
    return dated_answer(question, u, library, TODAY)


@pytest.mark.parametrize(
    ("question", "day", "expected", "article"),
    [
        (LIMIT, "2020-11-01", "3 tahun", "uu-13-2003/pasal-59"),
        (LIMIT, "2021-02-02", "5 tahun", "pp-35-2021/pasal-8"),
        (LIMIT, "2026-10-27", "5 tahun", "pp-35-2021/pasal-8"),
        (LIMIT, "2026-10-28", "4 tahun", "uu-27-2026/pasal-82"),
        (LEAVE, "2020-11-01", "tahun ketujuh", "uu-13-2003/pasal-79"),
        (LEAVE, "2020-11-02", "dapat memberikannya", "uu-13-2003/pasal-79"),
        (LEAVE, "2024-10-30", "dapat memberikannya", "uu-13-2003/pasal-79"),
        (LEAVE, "2024-10-31", "tertentu wajib", "uu-13-2003/pasal-79"),
        (EXPIRY, "2020-11-01", "tidak mewajibkan", "uu-13-2003/pasal-62"),
        (JKP, "2020-11-02", "masa kepesertaan", "uu-40-2004/pasal-46d"),
    ],
)
def test_words_and_evidence_on_the_boundary(library, question, day, expected, article):
    result = answer(library, question, day)
    assert result and expected in result.text
    assert article in {p.chunk.provision_id for p in result.evidence}
    assert not result.later
    for passage in result.evidence:
        assert passage.chunk.valid_on(date.fromisoformat(day))
        assert passage.quote == shown(body_of(passage.chunk), passage.spans)


def test_later_program_is_not_a_current_entitlement(library):
    result = answer(library, JKP, "2020-11-01")
    assert result and not result.text and not result.evidence
    assert [p.chunk.valid_from for p in result.later] == [date(2020, 11, 2)]


@pytest.mark.parametrize(
    ("question", "day"),
    [
        (LIMIT, "2020-11-02"),
        (LEAVE, "2026-10-28"),
        (EXPIRY, "2020-11-02"),
        ("Berapa uang kompensasi kalau kontrak habis?", "2019-06-01"),
        ("Kontrak diputus sebelum habis, dapat uang kompensasi?", "2019-06-01"),
        ("Berapa lama batas kontrak sewa termasuk perpanjangan?", "2022-01-01"),
        ("Apakah cuti panjang setelah 6 tahun dapat diganti uang?", "2025-01-01"),
        ("Berapa lama saya dapat JKP setelah PHK?", "2023-01-01"),
        ("Berapa batas lama kontrak yang sudah diperpanjang?", "2026-10-28"),
    ],
)
def test_unrelated_questions_and_missing_wordings_fall_through(library, question, day):
    assert answer(library, question, day) is None


def test_never_answer_a_comparison_or_use_incomplete_evidence(library):
    assert answer(library, JKP, "2023-01-01", "riwayat") is None
    right_only = Library(library.by_provision["uu-40-2004/pasal-46a"])
    assert answer(right_only, JKP, "2023-01-01") is None


def test_tax_scope():
    assert TAX_RATE.search("Pesangon kena pajak berapa persen?")
    assert TAX_RATE.search("Berapa tarif PPh 21?")
    assert not TAX_RATE.search("Upah sebelum pajak, berapa pesangon saya?")


def test_keyword_expansion_stays_on_topic():
    assert "alih daya" in hybrid_keywords("Apa aturan outsourcing?")
    assert hybrid_keywords("Outsourcing (alih daya)").count("alih daya") == 1
    assert "jaminan kehilangan pekerjaan" in hybrid_keywords(JKP).lower()
    assert "perjanjian kerja waktu tertentu" in hybrid_keywords(EXPIRY)
    assert "bulan upah" in hybrid_keywords("Berapa pesangon minimal?")
    for question in ("Apa itu PKWT?", "Berapa tarif pajak pesangon?", "Apa itu JKPX?"):
        assert hybrid_keywords(question) == question
