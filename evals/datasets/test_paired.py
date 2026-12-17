"""Reliability checks for saved evaluations. No corpus or chat model required."""

import csv

import pytest

from pasalkini.evals.judge import Ban, Point, Verdict, answer_digest, review_flags
from pasalkini.evals.metrics import ItemResult
from pasalkini.evals.paired import paired_report
from pasalkini.evals.runner import dataset_sha256
from pasalkini.evals.schema import load_golden


@pytest.fixture
def runs(tmp_path):
    item = load_golden()[0]
    row = ItemResult(
        id=item.id,
        question=item.question,
        as_of=item.as_of,
        split=item.split,
        category=item.category.value,
        context_ids=["law/a", "law/b"],
        retrieved=[],
        retrieval_ms=1,
        json_ok=True,
        answer="A",
        abstained=False,
    )
    meta = {"dataset": {"name": "golden", "sha256": dataset_sha256("golden")}}
    before, after = tmp_path / "before", tmp_path / "after"
    before.mkdir()
    after.mkdir()
    return (before, meta, [row]), (after, meta.copy(), [row.model_copy(deep=True)])


def grade(run, value, name="judge.csv", review=""):
    folder, _, rows = run
    with (folder / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "split", "grade", "answer_sha256", "review"])
        for row in rows:
            writer.writerow([row.id, row.split, value, answer_digest(row), review])


def test_same_answer_keeps_baseline_grade_and_exposes_disagreement(runs):
    before, after = runs
    grade(before, "wrong", "judge-dev.csv")
    grade(after, "correct", review="invalid verdict")
    result = "\n".join(paired_report(before, after))
    assert "1/1" in result
    assert "1 correct / 0 partly / 0 wrong | 0 correct / 0 partly / 1 wrong" in result
    assert "Review judge inputs" in result


def test_inspected_held_out_families_get_a_row_of_their_own(runs):
    before, after = runs
    row = before[2][0]
    held_out = row.model_copy(update={"id": "sektoral-001-b", "split": "test"})
    other = row.model_copy(update={"id": "lembur-001-b", "split": "test"})
    for run in (before, after):
        run[2][:] = [held_out.model_copy(), other.model_copy()]
    for run in (before, after):
        grade(run, "correct")

    shown = "\n".join(paired_report(before, after, {"sektoral"}))
    assert "| test, not inspected | 1 |" in shown and "| test | 2 |" in shown
    assert "test, not inspected" not in "\n".join(paired_report(before, after, set()))


@pytest.mark.parametrize("updates", [{"answer": "B"}, {"abstained": True}])
def test_changed_answer_uses_new_grade(runs, updates):
    before, after = runs
    after[2][0] = after[2][0].model_copy(update=updates)
    grade(before, "correct")
    grade(after, "wrong")
    text = "\n".join(paired_report(before, after))
    assert "0 correct / 0 partly / 1 wrong | 0 correct / 0 partly / 1 wrong" in text
    assert "1 with identical ordered context IDs" in text


@pytest.mark.parametrize("issue", ["stale", "duplicate", "missing", "dataset", "failed"])
def test_unmatched_grades_never_produce_a_score(runs, issue):
    before, after = runs
    grade(before, "correct")
    if issue != "missing":
        grade(after, "correct", "judge-dev.csv")
    if issue == "stale":
        after[2][0].answer = "different"
    elif issue == "duplicate":
        grade(after, "wrong", "judge-test.csv")
    elif issue == "dataset":
        after[1]["dataset"] = {"name": "golden", "sha256": "different"}
    elif issue == "failed":
        after[2][0].json_ok = False
    assert "No paired grades" in "\n".join(paired_report(before, after))


def test_retrieval_reordering_distinguished_from_source_change(runs):
    before, after = runs
    before[1]["retrieval_only"] = after[1]["retrieval_only"] = True
    after[2][0].context_ids.reverse()
    assert "changed on 1, including 0 with a different set" in "\n".join(
        paired_report(before, after)
    )
    after[2][0].context_ids[0] = "law/c"
    assert "including 1 with a different set" in "\n".join(paired_report(before, after))


def test_bad_judge_evidence_is_visible():
    point = Point(nomor=1, status="ada")
    verdict = Verdict(
        poin=[point, point], larangan=[Ban(nomor=42, dilanggar=False)], keliru="absent text"
    )
    flags = review_flags(load_golden()[0], "X" * 3001, verdict)
    assert "duplicate points" in flags
    assert "duplicate prohibitions" in flags
    assert "truncated" in flags
    assert "quote not found" in flags
