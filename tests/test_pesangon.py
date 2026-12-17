"""Severance calculator: cases computed by hand from the article texts."""

import json
from datetime import date

import pytest

from pasalkini.corpus import load_corpus
from pasalkini.evals.metrics import matches
from pasalkini.paths import PROCESSED_DIR
from pasalkini.tools.pesangon import (
    CalculatorError,
    completed_months,
    hitung_kompensasi_pkwt,
    hitung_pesangon,
    rules,
)


def amounts(result) -> dict[str, int | None]:
    return {line.component: line.amount for line in result.lines}


def test_completed_months_counts_whole_months_only():
    assert completed_months(date(2018, 3, 1), date(2023, 6, 1)) == 63
    assert completed_months(date(2018, 3, 15), date(2023, 6, 14)) == 62


def test_calc_001_closure_after_two_years_of_losses_in_2023():
    """PP 35/2021 Pasal 44(1): 0,5 x 6 months + 1 x 2 months, at Rp6.000.000."""
    r = hitung_pesangon(date(2018, 3, 1), date(2023, 6, 1), 6_000_000, "tutup_rugi_2_tahun")
    assert (r.regime, r.service) == ("pp-35-2021", "5 tahun 3 bulan")
    got = amounts(r)
    assert got["Uang pesangon"] == 18_000_000
    assert got["Uang penghargaan masa kerja"] == 12_000_000
    assert r.total == 30_000_000 and not r.minimum


def test_efficiency_closure_in_2019_uses_uu_13_2003_and_the_15_percent():
    """UU 13/2003 Pasal 164(3): 2 x 5 months + 1 x 2 months + 15% of both, at Rp5.000.000."""
    r = hitung_pesangon(date(2015, 3, 15), date(2019, 3, 15), 5_000_000, "tutup_efisiensi")
    got = amounts(r)
    assert r.regime == "uu-13-2003" and r.minimum
    assert got["Uang pesangon"] == 50_000_000
    assert got["Uang penghargaan masa kerja"] == 10_000_000
    assert got["UPH: penggantian perumahan serta pengobatan dan perawatan"] == 9_000_000
    assert any("MK 19/PUU-IX/2011" in n for n in r.notes)


def test_after_mk_168_severance_is_a_minimum():
    r = hitung_pesangon(date(2015, 1, 1), date(2025, 6, 1), 5_000_000, "efisiensi_karena_rugi")
    assert r.minimum and any("MK 168" in n for n in r.notes)
    assert "UPH: penggantian perumahan serta pengobatan dan perawatan" not in amounts(r)


def test_resignation_gets_rights_and_separation_pay_only():
    r = hitung_pesangon(date(2019, 1, 1), date(2022, 6, 1), 5_000_000, "mengundurkan_diri")
    got = amounts(r)
    assert "Uang pesangon" not in got and got["Uang pisah"] is None and r.total == 0


def test_unused_leave_uses_the_daily_wage_approximation():
    r = hitung_pesangon(date(2019, 1, 1), date(2022, 6, 1), 4_200_000, "pensiun", sisa_cuti_hari=5)
    assert amounts(r)["UPH: cuti tahunan yang belum diambil"] == 1_000_000  # 4.2m / 21 x 5


def test_gap_between_cipta_kerja_and_pp_35_is_refused():
    r = hitung_pesangon(date(2015, 1, 1), date(2020, 12, 1), 5_000_000, "pailit")
    assert r.regime == "celah-2020" and r.unsupported and not r.lines


def test_micro_and_small_business_amounts_are_by_agreement():
    r = hitung_pesangon(
        date(2015, 1, 1), date(2022, 6, 1), 3_000_000, "pailit", usaha_mikro_kecil=True
    )
    assert "Pasal 59" in r.unsupported


def test_unknown_reason_lists_the_valid_ones():
    with pytest.raises(CalculatorError, match="pilihan: "):
        hitung_pesangon(date(2015, 1, 1), date(2022, 6, 1), 3_000_000, "dipecat")


@pytest.mark.parametrize(
    ("start", "end", "wage", "expected"),
    [
        (date(2021, 9, 15), date(2022, 3, 15), 4_000_000, 2_000_000),  # calc-002
        (date(2020, 7, 15), date(2021, 7, 15), 4_500_000, 4_500_000),  # date-004
        (date(2021, 1, 1), date(2022, 7, 1), 4_000_000, 6_000_000),  # 18 months
    ],
)
def test_pkwt_compensation(start, end, wage, expected):
    r = hitung_kompensasi_pkwt(start, end, wage)
    assert r.total == expected


def test_no_pkwt_compensation_before_cipta_kerja():
    r = hitung_kompensasi_pkwt(date(2018, 1, 1), date(2019, 6, 1), 4_000_000)
    assert r.total == 0 and "Pasal 62" in r.notes[0]


def test_every_rule_cites_an_article_in_the_corpus():
    if not (PROCESSED_DIR / "uu-13-2003.json").exists():
        pytest.skip("corpus not parsed")
    chunk_ids = [c.source_id for c in load_corpus()]
    # UU 27/2026 is staged (parsed, not yet in the corpus): its article IDs come from the parse.
    staged = PROCESSED_DIR / "uu-27-2026.json"
    if staged.exists():
        chunk_ids += [a["source_id"] for a in json.loads(staged.read_text("utf-8"))["articles"]]
    for regime in rules()["regimes"]:
        cited = [regime.get("tables_basis")] + [
            r["basis"] for r in regime.get("reasons", {}).values()
        ]
        for source_id in filter(None, cited):
            assert any(matches(c, source_id) for c in chunk_ids), source_id


# ---------------------------------------------------------------- UU 27/2026, from 28 Oktober 2026

NEW_LAW = date(2026, 10, 28)


def test_pp_35_rules_end_the_day_before_the_new_law():
    assert hitung_pesangon(None, date(2026, 10, 27), None, "pailit").regime == "pp-35-2021"
    assert hitung_pesangon(None, NEW_LAW, None, "pailit").regime == "uu-27-2026"


def test_permanent_closure_pays_one_and_a_half_upmk():
    """UU 27/2026 Pasal 238: 1 x 6 months + 1,5 x 2 months, at Rp6.000.000, 5 years 3 months."""
    r = hitung_pesangon(date(2021, 8, 1), date(2026, 11, 1), 6_000_000, "tutup_permanen")
    got = amounts(r)
    assert got["Uang pesangon"] == 36_000_000
    assert got["Uang penghargaan masa kerja"] == 18_000_000
    assert r.total == 54_000_000 and r.minimum
    assert "UU 27/2026 Pasal 232 ayat (2): besaran uang pesangon paling sedikit." in r.notes
    assert not any(line.component.startswith("UPH: penggantian perumahan") for line in r.lines)


@pytest.mark.parametrize(
    ("reason", "pesangon", "upmk", "basis"),
    [
        ("pailit", 1, 1, "uu-27-2026/pasal-240"),  # 0,5 under PP 35/2021
        ("pensiun", 2, 1, "uu-27-2026/pasal-247"),  # 1,75 under PP 35/2021
        ("pengusaha_melakukan_pelanggaran", 2, 1, "uu-27-2026/pasal-241"),
        ("pelanggaran_setelah_sp3", 1, 1, "uu-27-2026/pasal-244"),
        ("sakit_berkepanjangan", 2, 2, "uu-27-2026/pasal-246"),
        ("ditahan_tidak_merugikan_perusahaan", 0, 1, "uu-27-2026/pasal-245"),
    ],
)
def test_new_law_multipliers(reason, pesangon, upmk, basis):
    r = hitung_pesangon(None, date(2026, 12, 1), None, reason)
    assert r.multipliers == {"pesangon": pesangon, "upmk": upmk}
    assert r.reason.endswith(f"({basis})")


def test_retirement_mentions_the_pension_programme_offset():
    r = hitung_pesangon(None, date(2026, 12, 1), None, "pensiun")
    assert any("Pasal 248" in note for note in r.notes)


def test_resignation_after_the_new_law_names_the_minimum_separation_pay():
    r = hitung_pesangon(date(2020, 1, 1), date(2026, 12, 1), 5_000_000, "mengundurkan_diri")
    separation = next(line for line in r.lines if line.component == "Uang pisah")
    assert "paling sedikit 1 bulan upah (UU 27/2026 Pasal 233 ayat (2))" in separation.formula
    assert separation.amount is None


def test_efficiency_is_no_reason_under_the_new_law():
    r = hitung_pesangon(date(2020, 1, 1), date(2026, 12, 1), 5_000_000, "efisiensi")
    assert r.unsupported.startswith("UU 27/2026 Pasal 231 tidak lagi memuat efisiensi")
    assert r.lines == [] and r.total == 0


def test_micro_and_small_business_under_the_new_law():
    r = hitung_pesangon(None, date(2026, 12, 1), None, "pailit", usaha_mikro_kecil=True)
    assert "UU 27/2026 Pasal 250" in r.unsupported


def test_severance_questions_get_the_new_laws_table_article():
    from pasalkini.tools.pesangon import table_articles

    assert table_articles(date(2026, 12, 1)) == ["uu-27-2026/pasal-232"]
    assert table_articles(date(2023, 6, 1)) == ["uu-13-2003/pasal-156", "pp-35-2021/pasal-40"]


def test_pkwt_compensation_after_the_new_law_cites_pasal_88_and_says_it_is_a_reading():
    r = hitung_kompensasi_pkwt(date(2026, 1, 1), date(2026, 12, 1), 6_000_000)
    assert r.regime == "uu-27-2026" and r.total == 5_500_000  # 11/12 x Rp6.000.000
    assert r.lines[0].basis.startswith("uu-27-2026/pasal-88")
    assert any("bacaan PasalKini" in note for note in r.notes)
