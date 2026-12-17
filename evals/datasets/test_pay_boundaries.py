"""Probe pay rules with new phrasings and neighboring dates, without calling a model."""

from datetime import date

import pytest

from pasalkini.answer.context import Library
from pasalkini.answer.rules import dated_answer
from pasalkini.answer.understand import Understanding
from pasalkini.answer.verify import body_of
from pasalkini.temporal.corpus import load_dated_corpus

TABLE = "Apakah tabel pesangon menetapkan batas minimum?"
HOUSING = "Apa UPH masih termasuk biaya perumahan?"
DEFER = "Bisa menunda UMR kalau pemberi kerja tak mampu membayar?"
SECTOR = "Gubernur boleh atau wajib menetapkan UMS?"
FORMULA = "Apa rumus kenaikan UMP tahunan?"
SMALL = "Upah minimum berlaku bagi usaha kecil?"


@pytest.fixture(scope="module")
def library():
    return Library(load_dated_corpus())


def ask(library, text, when, intent="jelaskan", named=()):
    u = Understanding(intent, date.fromisoformat(when), "pemilih_tanggal", list(named))
    return dated_answer(text, u, library, date(2026, 12, 17))


@pytest.mark.parametrize(
    ("question", "day", "required", "source"),
    [
        (TABLE, "2020-11-01", "jumlah minimal", "uu-13-2003/pasal-156"),
        (TABLE, "2020-11-02", "tidak menyebut", "uu-11-2020/pasal-81/angka-44"),
        (TABLE, "2024-10-30", "tidak menyebut", "pp-35-2021/pasal-40"),
        (TABLE, "2024-10-31", "jumlah minimal", "mk-168-puu-xxi-2023/amar-22"),
        (TABLE, "2026-10-28", "faktor pengali", "uu-27-2026/pasal-232"),
        (HOUSING, "2020-11-01", "memenuhi syarat", "uu-13-2003/pasal-156"),
        (HOUSING, "2020-11-02", "tidak lagi", "uu-11-2020/pasal-81/angka-44"),
        (HOUSING, "2024-10-31", "tidak dipulihkan", "mk-168-puu-xxi-2023/amar-24"),
        (HOUSING, "2026-10-28", "tidak lagi", "uu-27-2026/pasal-232"),
        (DEFER, "2020-11-01", "Keputusan Menteri", "uu-13-2003/pasal-90"),
        (DEFER, "2020-11-02", "sudah dihapus", "uu-11-2020/pasal-81/angka-27"),
        (DEFER, "2026-10-27", "sudah dihapus", "perppu-2-2022/pasal-81/angka-30"),
        (DEFER, "2026-10-28", "audit eksternal", "uu-27-2026/pasal-140"),
        (SECTOR, "2020-11-01", "Gubernur dapat", "uu-13-2003/pasal-89"),
        (SECTOR, "2022-05-17", "telah dihapus", "uu-11-2020/pasal-81/angka-26"),
        (SECTOR, "2024-10-30", "tidak mengatur", "pp-51-2023/pasal-i/angka-2"),
        (SECTOR, "2024-10-31", "tidak wajib", "mk-168-puu-xxi-2023/amar-12"),
        (SECTOR, "2025-12-17", "tidak wajib", "pp-49-2025/pasal-i/angka-14"),
        (SECTOR, "2026-10-28", "tidak wajib", "uu-27-2026/pasal-137"),
        (FORMULA, "2023-11-09", "/ (A − B)", "pp-36-2021/pasal-26"),
        (FORMULA, "2023-11-10", "0,10 dan 0,30", "pp-51-2023/pasal-i/angka-3"),
        (FORMULA, "2025-12-17", "0,50 dan 0,90", "pp-49-2025/pasal-i/angka-7"),
        (FORMULA, "2026-10-28", "0,5 dan 1", "uu-27-2026/pasal-139"),
        (SMALL, "2020-11-01", "penangguhan", "uu-13-2003/pasal-90"),
        (SMALL, "2022-01-01", "25% di atas", "pp-36-2021/pasal-36"),
        (SMALL, "2026-10-28", "50% dari upah minimum", "uu-27-2026/pasal-144"),
    ],
)
def test_answer_and_source(library, question, day, required, source):
    result = ask(library, question, day)
    assert result and required in result.text
    assert source in {p.source_id for p in result.evidence}
    for p in result.evidence:
        assert p.chunk.valid_on(date.fromisoformat(day))
        assert all(body_of(p.chunk)[a:b] in p.quote for a, b in p.spans)
    if question == SECTOR and day >= "2024-10-31":
        assert "wajib menetapkan upah minimum sektoral provinsi" in result.text
        assert "kabupaten/kota" in result.text
        assert "tidak boleh" not in result.text


@pytest.mark.parametrize(
    "question",
    [
        "Berapa pesangon minimal untuk masa kerja 4 tahun?",
        "Bagaimana prosedur penangguhan upah minimum jika tidak mampu?",
        "Apakah usaha kecil wajib bayar pajak?",
        "Bandingkan tabel pesangon minimal sebelum dan sesudah putusan.",
        "Apakah gubernur wajib menetapkan upah minimum sektoral? Berapa nominalnya?",
        "Kapan gubernur harus menetapkan upah minimum sektoral?",
        "Berapa biaya pengobatan yang termasuk UPH?",
        "Bisa minta contoh rumus kenaikan upah minimum?",
    ],
)
def test_must_not_preempt_other_issues(library, question):
    assert ask(library, question, "2025-10-31") is None


def test_missing_ruling_or_named_history_is_not_a_direct_answer(library):
    missing = Library(library.by_provision["uu-13-2003/pasal-156"])
    assert ask(missing, TABLE, "2025-01-01") is None
    assert ask(library, HOUSING, "2025-01-01", "status", ["uu-13-2003/pasal-156"]) is None
    assert ask(library, HOUSING, "2025-01-01", "riwayat") is None
    assert ask(library, HOUSING, "2025-01-01", "status") is not None
