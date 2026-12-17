"""Plain words on the screens: full names of laws and explanations of legal words."""

from pasalkini.ui.plain import glossary, source_name, terms_in
from pasalkini.ui.render import glossary_html, validity_plain


def test_a_source_is_named_in_full():
    assert source_name("uu-27-2026/pasal-82", "uu-27-2026/pasal-82") == (
        "Pasal 82 Undang-Undang Nomor 27 Tahun 2026 tentang Pelindungan Ketenagakerjaan"
    )
    assert source_name("pp-35-2021/pasal-8", "pp-35-2021/pasal-8").startswith(
        "Pasal 8 Peraturan Pemerintah Nomor 35 Tahun 2021 tentang"
    )


def test_a_wording_an_amending_law_gave_says_which_law():
    named = source_name("uu-13-2003/pasal-59", "perppu-2-2022/pasal-81/angka-15")
    assert named.startswith("Pasal 59 Undang-Undang Nomor 13 Tahun 2003 tentang Ketenagakerjaan")
    assert named.endswith(", dengan bunyi dari Perppu 2/2022")


def test_a_law_outside_the_manifest_is_named_with_its_title():
    named = source_name("uu-40-2004/pasal-46a", "perppu-2-2022/pasal-82/angka-1")
    assert named.startswith(
        "Pasal 46A Undang-Undang Nomor 40 Tahun 2004 tentang Sistem Jaminan Sosial Nasional"
    )


def test_a_court_ruling_point():
    assert source_name("mk-168-puu-xxi-2023/amar-22", "mk-168-puu-xxi-2023/amar-22") == (
        "Putusan Mahkamah Konstitusi Nomor 168/PUU-XXI/2023, amar putusan nomor 22"
    )


def test_validity_in_plain_words():
    ended = {"valid_from": "2021-02-02", "valid_to": "2026-10-28", "title": "x (…; bersyarat)"}
    assert validity_plain(ended) == (
        "berlaku 2 Februari 2021 s.d. 27 Oktober 2026; berlaku dengan syarat"
    )
    assert validity_plain({"valid_from": "2026-10-28", "valid_to": None, "title": "x"}) == (
        "berlaku sejak 28 Oktober 2026"
    )


def test_terms_are_found_in_the_order_they_appear_and_capped():
    found = terms_in("Lihat ayat (2).", "Pesangon saat PHK dihitung dari upah.")
    # The reader's situation first, how laws are built last.
    assert [t.term for t in found] == ["Uang pesangon", "PHK", "Upah", "Ayat"]
    assert len(terms_in(" ".join(t.term for t in glossary()))) == 6


def test_abbreviations_match_in_capitals_only():
    assert [t.term for t in terms_in("pkwt")] == []
    assert [t.term for t in terms_in("karyawan kontrak")] == ["PKWT"]
    assert "PKWTT" not in [t.term for t in terms_in("PKWT berakhir")]


def test_every_glossary_entry_is_complete_and_plain():
    for term in glossary():
        assert term.plain and term.patterns, term.term
        assert "—" not in term.plain, term.term  # no em dashes in text shown to users


def test_the_glossary_box_names_the_article_its_wording_follows():
    shown = glossary_html("Saya di-PHK.")
    assert "<dt>PHK</dt>" in shown and "(lihat UU 27/2026 Pasal 1 angka 29)" in shown
    assert glossary_html("Tidak ada istilah di sini.") == ""
