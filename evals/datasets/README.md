# Evaluation datasets

`golden.jsonl` holds one test question per line. The schema lives in `src/pasalkini/evals/schema.py`, and `uv run pytest` checks every line.

## How to review a draft item

1. Read the articles named in `notes` in the official PDF, for the law that applied on `as_of`.
2. Fill `expected_sources` with source IDs, for example `uu-13-2003/pasal-59` or `perppu-2-2022/pasal-81/angka-15`. An instrument id on its own (`uu-11-2020`) means "anything from that instrument".
3. Add the wording of other versions of the same article to `must_not_cite`.
4. Write `expected_points`: short facts a correct answer must contain, in Bahasa Indonesia.
5. Set `"source": "human"` and `"review": "done"`. The tests will then require the fields above.

## Current state

78 items (42 dev, 36 test), all `review: needed`. A key becomes `done` only after a person has checked it against the official text; marking unchecked keys as done would turn possible errors into passing tests.

- The first 20 have keys drafted by an AI on 2026-09-30 from secondary sources (see `review-notes-2026-09-30.md`).
- The 41 added on 2026-10-01 have keys drafted from the parsed primary texts, with exact article, amendment-point or MK ruling IDs. Each item's `notes` gives its confidence.
- On 2026-10-01, `must_not_cite` of nine earlier items was extended with superseded wording: the original UU 13/2003 text of articles replaced on 2 November 2020, and UU 11/2020 itself for dates after it was revoked on 30 December 2022.
- 17 more were added to the **test** split on 2026-10-01 (`abstain-004` to `-008`, `adversarial-003` to `-005`, `calc-003` to `-005`, `changed-003` and `-004`, `stable-004` and `-005`, `date-006` and `-007`). Until then the test split had no out-of-scope, adversarial, calculation, what-changed or stable-rule question, so refusals and the calculator, which were tuned on dev, had no held-out number. Their keys were drafted from the parsed primary texts; the calculation keys were worked out by hand from the articles, not taken from the calculator.

Items dated 2026-09-30 (`status-*`, `abstain-*`, `adversarial-*`) must be re-checked when the new labor law takes effect.

`uv run pytest` checks that every article-, point- or ruling-level label matches a chunk of the parsed corpus. After changing keys, `uv run pasalkini rescore` recomputes the latest run without generating new answers.

## The same questions in other words (`variants.jsonl`)

One rewording of each of the 78 questions, written by an AI on 2026-10-02 after the app answered everyday phrasings worse than the set's own (`docs/eval-results.md`, sections 9 and 10).

```json
{"id": "pkwt-001-a-v", "variant_of": "pkwt-001-a", "style": "istilah", "question": "Kontrak kerja waktu tertentu paling lama boleh berapa tahun, kalau dihitung dengan perpanjangannya?"}
```

| `style` | Questions | What changes |
|---|---|---|
| `istilah` | 15 | Another term for the same thing: "kontrak kerja waktu tertentu" for PKWT, "cuti panjang", "UMR", "resign" |
| `santai` | 16 | The way people type it: "sih", "dong", "kasih", no formal terms |
| `cerita` | 18 | The question inside a short account of what happened |
| `susunan` | 29 | The same words in another order, or the law named in another way |

- **Only the wording is new.** The date, the split, the expected sources, `must_not_cite` and the key come from the original (`variant_of`), so a variant adds no legal claim to check. What a reviewer checks is that it still asks the same thing.
- `uv run pasalkini eval pasalkini --dataset variants` runs them. Run folders end in `-variants`.
- They are **not** part of the 78: not in the tables of sections 1 to 8, not in the CI snapshot.
- Tests (`tests/test_variants.py`) hold each variant to what code reads from its original: the same date, the same named articles, the same wage, nothing taken out as personal data.
- The split rule applies here too: fixes are made from the 42 development variants; the 36 held-out ones are looked at as totals.

## Kinds of forbidden sources

A `must_not_cite` label can mean either of two things:

- **Not yet in force** on `as_of`: a later instrument, such as `pp-35-2021` for a 2019 question.
- **No longer in force**: wording that was replaced, such as `uu-13-2003/pasal-59` for a 2022 question (amended by UU 11/2020), or `uu-11-2020` after 30 December 2022.

## UU 27/2026 transition (`uu27-transition.jsonl`)

Five pairs ask the same question on 27 and 28 October 2026. They cover contract duration, bankruptcy severance, overtime, contract probation, and a calculation for permanent closure. Two later cases cover the diploma-retention exception, including the question from Claude's handoff. Pairs stay in the same split. The earlier datasets continue to cover dates before the transition.

The draft keys use the copies of UU 27/2026, PP 35/2021, and Perppu 2/2022 in `data/raw/`. The notes identify the provisions. The post-transition keys flag conflicting or revoked provisions by ID. Older implementing provisions that remain compatible can still be cited.

```console
uv run pasalkini eval temporal-hybrid --retrieval-only --dataset uu27-transition
uv run pasalkini eval pasalkini --dataset uu27-transition
```

## Comparing repeat runs

For a before-and-after check, run `uv run pasalkini judge RUN` on each full answer run
and then `uv run pasalkini compare BEFORE AFTER`. Use the names of directories under
`evals/runs/`. To check one split, add `--split dev` or `--split test` to both commands.
Use a fresh run directory when repeating an experiment. Judging again replaces the
corresponding CSV. Comparison prefers `judge.csv` if present, otherwise it reads the
split files.

For two matching runs the comparison counts changes in the top five source IDs.
With complete grades it shows the raw grades and a second calculation that keeps the
earlier grade when the question, date, entire displayed answer and refusal decision
are identical. A difference between these columns measures grading variability.
A different generated answer can still be due to model variation. Neither column
measures agreement with a human reviewer.

**Held-out questions someone has read.** `inspected-heldout.txt` lists the held-out families
whose answers were read while changing the code (one family per line: the item id up to its
first "-", with date, who and why). Their held-out results are no longer independent, so the
comparison adds a row `test, not inspected` without them. Add a family as soon as anyone reads
one of its held-out answers, and report that row as the held-out result.

**Which code ran.** Each run's `config.json` records `git.code`, a hash of every file under
`src/pasalkini` and `sources` (committed or not, line endings ignored). Two runs with the same
hash ran the same code; "dirty" alone cannot tell uncommitted versions apart. The hash also
covers `ui/`, so a screen-only change gives a new hash without changing answers.

**Answer time.** Median seconds per question also moves with the machine: between the phase 4
runs and the pay-rule runs of 2026-12-17, the 45 golden answers that stayed word for word the
same went from a median of 2.0 s to 0.7 s. Compare times only between runs made back to back.

New judge CSVs include the model's point-by-point verdict, a hash of the displayed
answer and its question, and review flags. Check rows flagged for truncation, missing
or duplicated judgments, unreadable output or an alleged quote absent from the answer.
Flags do not change the raw grades. Older CSVs cannot verify the link between grade
and answer. Comparison reports that limitation and rejects mismatched hashes on new
grades. The keys must match the dataset fingerprint of each run.

With the local corpus built, run `uv run pytest -q tests evals/datasets` to include
the offline date-boundary and comparison probes. The pay probes use different
wordings and dates from the main evaluation. The annual formula transcriptions
were checked against the ministry's digital texts for [PP 36/2021](https://jdih.kemnaker.go.id/peraturan/baca_digital/1724),
[PP 51/2023](https://jdih.kemnaker.go.id/peraturan/baca_digital/2406),
[PP 49/2025](https://jdih.kemnaker.go.id/peraturan/baca_digital/2802) and
[UU 27/2026](https://jdih.kemnaker.go.id/peraturan/baca_digital/3126).
Some extracted source lines lose fraction bars or misread Greek letters. Check
the original text for those symbols.

The pay work on 2026-12-17 inspected the test families `upah-001`, `sektoral-001`
and `uph-001`. Treat their nine cases per dataset as regression checks. Report
the other 27 test cases separately when measuring generalization. Keep the original
splits and draft keys intact so historical runs remain comparable.

## Rules

- Keep the two or three items of a `pair_id` in the same split.
- Never tune prompts or retrieval on `split: test`.
- `as_of` is the date that decides which law applies: the dismissal date, the contract signing date, and so on.
