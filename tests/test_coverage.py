"""No answers for dates on which a law that is not in the corpus applies."""

from datetime import date

import pytest
from test_answer_pipeline import CHUNKS, CONFIG, INDEX, QUERY, ScriptedChat
from test_service import make_service

from pasalkini.answer.pipeline import GAP_REFERRAL, Pipeline
from pasalkini.coverage import Gap, coverage_gap
from pasalkini.sources import load_manifest
from pasalkini.tools.pesangon import CalculatorError

NEW_LAW = date(2026, 10, 28)
GAP = Gap(NEW_LAW, "UU 27/2026 tentang Pelindungan Ketenagakerjaan")


def test_no_gap_now_that_uu_27_2026_is_in_the_corpus():
    assert load_manifest().get("uu-27-2026").status == "active"
    assert coverage_gap(load_manifest()) is None


@pytest.mark.parametrize("status", ["pending", "staged"])
def test_a_law_not_yet_active_stops_answers_from_its_start_date(status):
    manifest = load_manifest()
    manifest.get("uu-27-2026").status = status
    assert coverage_gap(manifest) == GAP


def test_no_gap_for_a_pending_law_without_a_start_date():
    manifest = load_manifest()
    new_law = manifest.get("uu-27-2026")
    new_law.status, new_law.in_force_on = "pending", None
    assert coverage_gap(manifest) is None


def test_the_gap_starts_on_the_day_the_law_took_effect():
    assert not GAP.covers(date(2026, 10, 27))
    assert GAP.covers(NEW_LAW) and GAP.covers(date(2026, 12, 17))


def ask(day, intent="jelaskan", today=date(2026, 12, 17)):
    chat = ScriptedChat(intent=intent)
    pipeline = Pipeline(CONFIG, CHUNKS, INDEX, None, chat=chat, today=today, gap=GAP)
    return chat, pipeline.run("Berapa jam lembur maksimal?", day, QUERY)


def test_a_question_dated_after_the_new_law_is_declined_without_a_search():
    chat, outcome = ask(date(2026, 11, 1))
    assert outcome.abstained and outcome.referral == GAP_REFERRAL
    assert outcome.answer.startswith("PasalKini belum dapat menjawab untuk 1 November 2026.")
    assert "UU 27/2026 tentang Pelindungan Ketenagakerjaan" in outcome.answer
    assert "sebelum 28 Oktober 2026" in outcome.answer
    assert outcome.context == [] and outcome.citations == []
    assert [name for name, _ in chat.calls] == ["Classification"]  # no quotes, no answer


def test_a_question_without_a_date_is_asked_about_today():
    _, outcome = ask(None)
    assert outcome.abstained and "17 Desember 2026" in outcome.answer


def test_a_calculation_after_the_new_law_is_not_made():
    chat, outcome = ask(date(2026, 11, 1), intent="hitung")
    assert outcome.abstained and outcome.calculation is None
    assert [name for name, _ in chat.calls] == ["Classification"]


def test_the_day_before_the_new_law_is_still_answered():
    _, outcome = ask(date(2026, 10, 27))
    assert not outcome.answer.startswith("PasalKini belum dapat menjawab")


def test_a_refusal_for_another_field_of_law_stays_a_refusal():
    _, outcome = ask(date(2026, 11, 1), intent="di_luar_cakupan")
    assert "di luar cakupan" in outcome.answer


def test_without_a_gap_every_date_is_answered():
    chat = ScriptedChat()
    pipeline = Pipeline(CONFIG, CHUNKS, INDEX, None, chat=chat, today=NEW_LAW, gap=None)
    outcome = pipeline.run("Berapa jam lembur maksimal?", date(2026, 11, 1), QUERY)
    assert not outcome.answer.startswith("PasalKini belum dapat menjawab")


@pytest.fixture
def service(tmp_path):
    found = make_service(tmp_path, today=date(2026, 12, 17))
    found.pipeline.gap = GAP
    return found


def test_the_calculators_refuse_a_date_after_the_new_law(service):
    with pytest.raises(CalculatorError, match="UU 27/2026"):
        service.severance(date(2020, 1, 1), date(2026, 11, 1), 5_000_000, "efisiensi")
    with pytest.raises(CalculatorError, match="sebelum 28 Oktober 2026"):
        service.pkwt_compensation(date(2026, 1, 1), NEW_LAW, 5_000_000)


def test_the_calculators_still_work_the_day_before(service):
    result = service.pkwt_compensation(date(2026, 1, 1), date(2026, 10, 27), 5_000_000)
    assert result["as_of"] == "2026-10-27"


def test_old_text_shown_for_a_later_date_carries_a_warning(service):
    later = service.law("uu-13-2003", date(2026, 11, 1))
    assert later["warning"].startswith("Perhatian: sejak 28 Oktober 2026 berlaku UU 27/2026")
    assert service.law("uu-13-2003", date(2026, 10, 27))["warning"] is None
    assert service.provision("uu-13-2003/pasal-78", date(2026, 11, 1))["warning"]
    assert service.history("uu-13-2003/pasal-78")["warning"]  # its timeline runs to today


def test_health_says_until_when_questions_are_answered(service):
    assert service.health()["corpus"]["answers_until"] == "2026-10-28"
