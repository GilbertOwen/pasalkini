"""Compare grades on matched answers without crediting a change of grader opinion."""

import csv
from pathlib import Path

from pasalkini.evals.judge import GRADES, answer_digest, totals
from pasalkini.evals.metrics import ItemResult, table
from pasalkini.evals.runner import dataset_sha256
from pasalkini.evals.schema import GOLDEN_PATH

Run = tuple[Path, dict, list[ItemResult]]
INSPECTED_PATH = GOLDEN_PATH.with_name("inspected-heldout.txt")


def inspected_families(path: Path = INSPECTED_PATH) -> set[str]:
    """Held-out families someone has read while changing the code (first word of each line)."""
    if not path.exists():
        return set()
    lines = path.read_text(encoding="utf-8").splitlines()
    return {line.split()[0] for line in lines if line.strip() and not line.startswith("#")}


def family(item_id: str) -> str:
    return item_id.split("-")[0]


def saved_grades(folder: Path, answers: dict[str, ItemResult]) -> dict[str, dict]:
    """Use a full judge run or the two split files, never mix them."""
    full = folder / "judge.csv"
    files = [full] if full.exists() else sorted(folder.glob("judge-*.csv"))
    grades = {}
    for path in files:
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                key = row["id"]
                if key not in answers:
                    continue
                result = answers[key]
                if key in grades or row["grade"] not in GRADES or row["split"] != result.split:
                    raise ValueError(f"invalid or duplicate grade for {key} in {folder.name}")
                if row.get("answer_sha256") and row["answer_sha256"] != answer_digest(result):
                    raise ValueError(f"answer changed after grading {key} in {folder.name}")
                grades[key] = row
    if grades.keys() != answers.keys():
        raise ValueError(f"missing {len(answers) - len(grades)} grades in {folder.name}")
    return grades


def paired_report(before: Run, after: Run, inspected: set[str] | None = None) -> list[str]:
    """Leave raw totals visible. The paired column uses the first grade only where the
    entire displayed answer, abstention, date and question are identical. Held-out questions
    from inspected families (evals/datasets/inspected-heldout.txt) are also left out on a row
    of their own, since their result is no longer independent.
    """
    inspected = inspected_families() if inspected is None else inspected
    old_path, old_meta, old_rows = before
    new_path, new_meta, new_rows = after
    data = old_meta.get("dataset", {})
    if not data.get("sha256") or data != new_meta.get("dataset"):
        return ["", "No paired grades because the datasets differ or lack fingerprints."]
    if data["sha256"] != dataset_sha256(data["name"]):
        return ["", "No paired grades because the answer keys changed."]
    old, new = [{r.id: r for r in rows} for rows in (old_rows, new_rows)]
    if (
        old.keys() != new.keys()
        or len(old) != len(old_rows)
        or len(new) != len(new_rows)
        or any(
            (r.question, r.as_of, r.split) != (new[i].question, new[i].as_of, new[i].split)
            for i, r in old.items()
        )
    ):
        return ["", "No paired grades because the question sets differ or contain duplicates."]
    # Compare IDs, not only label recall. An instrument-level label can match
    # two entirely different articles and leave recall unchanged.
    changed_sets = sum(set(old[i].context_ids[:5]) != set(new[i].context_ids[:5]) for i in old)
    changed_lists = sum(old[i].context_ids[:5] != new[i].context_ids[:5] for i in old)
    report = [
        "",
        f"Matched {len(old)} questions in {old_path.name} → {new_path.name}. "
        f"Top-five source IDs changed on {changed_lists}, including {changed_sets} "
        "with a different set of sources.",
    ]
    if old_meta.get("models") != new_meta.get("models"):
        report.append("Model digests differ between runs.")
    if old_meta.get("corpus", {}).get("fingerprint") != new_meta.get("corpus", {}).get(
        "fingerprint"
    ):
        report.append("Corpus fingerprints differ between runs.")
    if old_meta.get("retrieval_only") or new_meta.get("retrieval_only"):
        return report
    if any(not r.json_ok or not r.answer for r in old_rows + new_rows):
        return [*report, "No paired grades because there are failed or missing answers."]
    same = {i for i in old if answer_digest(old[i]) == answer_digest(new[i])}
    changed = old.keys() - same
    same_context = sum(old[i].context_ids == new[i].context_ids for i in changed)
    report.append(
        f"Answers or refusal decisions changed on {len(changed)} questions, including "
        f"{same_context} with identical ordered context IDs."
    )
    try:
        first, second = saved_grades(old_path, old), saved_grades(new_path, new)
    except ValueError as error:
        return [*report, f"No paired grades because of {error}."]
    drift = {i for i in same if first[i]["grade"] != second[i]["grade"]}
    flagged = {i for i in old if first[i].get("review") or second[i].get("review")}
    rows = []
    groups = {
        split: {i for i, r in old.items() if split == "all" or r.split == split}
        for split in ["all", *sorted({r.split for r in old_rows})]
    }
    untouched = {i for i in groups.get("test", set()) if family(i) not in inspected}
    if untouched != groups.get("test", set()):
        groups["test, not inspected"] = untouched
    for split, ids in groups.items():
        rows.append(
            [
                split,
                str(len(ids)),
                totals({i: first[i]["grade"] for i in ids}),
                totals({i: second[i]["grade"] for i in ids}),
                totals({i: (first if i in same else second)[i]["grade"] for i in ids}),
                f"{len(drift & ids)}/{len(same & ids)}" if same & ids else "n/a",
            ]
        )
    report += [
        "",
        *table(
            [
                "Split",
                "N",
                "Before",
                "After",
                "After holding identical answers fixed",
                "Grade changes on identical answers",
            ],
            rows,
        ),
        "",
        "The fixed column keeps the first grade for identical answers. Changed answers "
        "keep their new grade. Both grades can still be wrong.",
    ]
    if "test, not inspected" in groups:
        report.append(
            "'test, not inspected' leaves out the held-out families listed in "
            "evals/datasets/inspected-heldout.txt: someone read their answers while changing "
            "the code, so only the remaining held-out questions are independent evidence."
        )
    if any(not row.get("answer_sha256") for row in [*first.values(), *second.values()]):
        report.append("Legacy grades have no saved answer hash. Pairing uses the saved outputs.")
    if drift:
        report.append("Review changed grades on identical answers for " + ", ".join(sorted(drift)))
    if flagged:
        report.append("Review judge inputs or verdicts for " + ", ".join(sorted(flagged)))
    return report
