"""UU 27/2026 in the timeline: built in memory with the staged law included, the way it will be
once the law is active. Skipped until the documents are parsed on this machine."""

from datetime import date

import pytest

from pasalkini.answer.context import Library, history_of, status_sentence
from pasalkini.answer.pipeline import changed_since, enacted_laws
from pasalkini.corpus import short_name
from pasalkini.paths import PROCESSED_DIR
from pasalkini.sources import load_manifest
from pasalkini.temporal.build import build_versions
from pasalkini.temporal.corpus import ruling_ends, version_chunk
from pasalkini.temporal.events import extract_events
from pasalkini.temporal.model import Version, removal_word, removed_by

NEW_LAW = date(2026, 10, 28)
DAY_BEFORE = date(2026, 10, 27)


def test_removal_word():
    assert removal_word("Pasal 59 dicabut.") == "dicabut"
    assert removal_word("Pasal 64 dihapus.") == "dihapus"
    assert removal_word("(1) Izin usaha dapat dicabut.\n(2) lain") == "dihapus"  # article text
    assert removal_word("Pasal 61A dicabut.\n\nCatatan:\n- [uu-27-2026/pasal-311] …") == "dicabut"


def version(pid, start, end, status="in_force", rulings=()):
    return Version(
        version_id=f"{pid}@{start}",
        provision_id=pid,
        label="Pasal 1",
        source_id=pid,
        text="teks",
        valid_from=start,
        valid_to=end,
        status=status,
        rulings=list(rulings),
    )


def test_a_ruling_ends_when_every_article_it_ruled_on_has_gone():
    point = "mk-1/amar-2"
    versions = [
        version("uu-1/pasal-1", date(2003, 1, 1), date(2012, 1, 1)),
        version("uu-1/pasal-1", date(2012, 1, 1), date(2020, 11, 2), "conditional", [point]),
        version("uu-1/pasal-1", date(2020, 11, 2), date(2022, 12, 30), "repealed"),
        version("uu-1/pasal-1", date(2022, 12, 30), None, "repealed"),
        version("uu-1/pasal-2", date(2012, 1, 1), None, "conditional", ["mk-1/amar-3"]),
    ]
    # Gone since the first deletion; the point on an article that still applies does not end.
    assert ruling_ends(versions) == {point: date(2020, 11, 2)}


@pytest.fixture(scope="module")
def built():
    if not (PROCESSED_DIR / "uu-27-2026.json").exists():
        pytest.skip("UU 27/2026 not parsed yet; run `uv run pasalkini parse`")
    manifest = load_manifest()
    events, _ = extract_events(manifest, include_staged=True)
    versions, warnings = build_versions(events)
    names = {i.id: short_name(i) for i in manifest.instruments if i.number}
    chunks = [version_chunk(v, names) for v in versions]
    return events, versions, warnings, Library(chunks, enacted_laws())


def test_the_new_law_counts_only_when_included():
    if not (PROCESSED_DIR / "uu-27-2026.json").exists():
        pytest.skip("UU 27/2026 not parsed yet")
    manifest = load_manifest()
    manifest.get("uu-27-2026").status = "staged"
    staged, _ = extract_events(manifest)
    assert not any(e.source_id.startswith("uu-27-2026") for e in staged)
    assert any(e.op == "revoke_instrument" for e in staged)  # older manual events still count
    active, _ = extract_events(load_manifest())  # active since 2026-12-17
    assert any(e.op == "repeal_law" for e in active)


def test_every_article_of_uu_13_2003_ends_and_the_new_law_begins(built):
    events, versions, warnings, _ = built
    assert warnings == []
    assert sum(e.op == "enact" and e.target.startswith("uu-27-2026/") for e in events) == 313
    on_new = [v for v in versions if v.valid_on(NEW_LAW)]
    assert {v.status for v in on_new if v.instrument_id == "uu-13-2003"} == {"repealed"}
    assert sum(v.instrument_id == "uu-27-2026" and v.status == "in_force" for v in on_new) == 313
    for pp in ("pp-35-2021", "pp-36-2021", "permenaker-7-2026"):
        assert {v.status for v in on_new if v.instrument_id == pp} <= {"conditional", "repealed"}
    # Nothing before the new law changes because of it.
    for v in versions:
        if v.valid_from < NEW_LAW and v.valid_to and v.valid_to > NEW_LAW:
            pytest.fail(f"{v.version_id} runs across 28 Oktober 2026")


def test_mk_168_rulings_end_with_the_articles_they_ruled_on(built):
    _, versions, _, _ = built
    ends = ruling_ends(versions)
    assert ends["mk-168-puu-xxi-2023/amar-2"] == NEW_LAW
    assert ends["mk-19-puu-ix-2011/amar-2"] == date(2020, 11, 2)  # Pasal 164 deleted in 2020


def test_code_says_the_article_was_revoked_by_the_new_law(built):
    _, _, _, library = built
    sentence = status_sentence(library, "uu-13-2003/pasal-59", date(2026, 12, 1))
    assert sentence == (
        "UU 13/2003 Pasal 59 sudah tidak berlaku pada 1 Desember 2026: pasal ini dicabut sejak "
        "28 Oktober 2026 oleh UU 27/2026."
    )
    history = history_of(library, "uu-13-2003/pasal-59", date(2026, 12, 1))
    assert "- sejak 28 Oktober 2026: dicabut oleh UU 27/2026 [uu-27-2026/pasal-311]" in history
    assert history.endswith(
        "Pada 1 Desember 2026: sudah dicabut. Dicabut sejak 28 Oktober 2026; dasarnya sekarang "
        "UU 27/2026 [uu-27-2026/pasal-311]."
    )
    # Deleted by Cipta Kerja long before: still said to be deleted, not revoked.
    assert "dihapus sejak 2 November 2020" in status_sentence(
        library, "uu-13-2003/pasal-164", date(2026, 12, 1)
    )


def test_an_answer_about_2025_says_the_article_was_revoked_since(built):
    _, _, _, library = built
    cited = library.versions("uu-13-2003/pasal-79", date(2025, 6, 1), history=False)
    notes = changed_since(library, cited, date(2026, 12, 17))
    assert notes == ["- UU 13/2003 Pasal 79: dicabut sejak 28 Oktober 2026 [uu-27-2026/pasal-311]."]
    assert changed_since(library, cited, DAY_BEFORE) == []  # not yet, the day before


def test_removal_word_for_a_superseded_article():
    text = "Pasal 8 tidak berlaku lagi karena bertentangan dengan UU 27/2026 Pasal 82 ayat (2)."
    assert removal_word(text) == "tidak berlaku lagi"
    assert removed_by(text) == "karena bertentangan dengan"
    assert removed_by("Pasal 59 dicabut.") == removed_by("Pasal 64 dihapus.") == "oleh"


def test_pp_35_articles_that_contradict_the_new_law_stop_applying(built):
    _, _, _, library = built
    sentence = status_sentence(library, "pp-35-2021/pasal-8", date(2026, 12, 1))
    assert sentence == (
        "PP 35/2021 Pasal 8 sudah tidak berlaku pada 1 Desember 2026: pasal ini tidak berlaku "
        "lagi sejak 28 Oktober 2026 karena bertentangan dengan UU 27/2026."
    )
    # An article that agrees with the new law stays, conditional (Pasal 57: death, 2 x).
    pasal_57 = library.versions("pp-35-2021/pasal-57", date(2026, 12, 1), history=False)
    assert pasal_57[0].status == "conditional"
    # Before the new law, Pasal 8 still applied.
    assert library.versions("pp-35-2021/pasal-8", DAY_BEFORE, history=False)[0].status != (
        "repealed"
    )
