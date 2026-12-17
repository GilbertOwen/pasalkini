# Evaluation run: 20261217-181333-temporal-hybrid-uu27-transition-retrieval

**Pipeline:** `temporal-hybrid`: Ablation: temporal with dense + BM25 fused by RRF.

- Models: `qwen3-embedding:0.6b` (ac6da0dfba84)
- Git commit: `ddce5f0dde` (uncommitted changes)
- Corpus: 1525 chunks, fingerprint `7cc74994f21feeab`
- Dataset: uu27-transition, 12 items, sha256 `88ec4f8a77ab`
- Mode: retrieval only

> **Provisional.** 0 of 12 answer keys have been checked by a person. The rest are drafts, so these numbers can move when the keys are reviewed.

| Group | Items | Recall@5 | Hit@5 | Stale text in top 5 | Answer cites stale source | Answer cites expected source | Cites an ID not in context | Valid JSON | Median answer s |
|---|---|---|---|---|---|---|---|---|---|
| All | 12 | 1.00 | 100% (12/12) | 0% (0/10) | n/a | n/a | n/a | n/a | n/a |
| calculation | 2 | 1.00 | 100% (2/2) | 0% (0/2) | n/a | n/a | n/a | n/a | n/a |
| stable_rule | 2 | 1.00 | 100% (2/2) | n/a | n/a | n/a | n/a | n/a | n/a |
| temporal_trap | 8 | 1.00 | 100% (8/8) | 0% (0/8) | n/a | n/a | n/a | n/a | n/a |
| split: dev | 6 | 1.00 | 100% (6/6) | 0% (0/4) | n/a | n/a | n/a | n/a | n/a |
| split: test | 6 | 1.00 | 100% (6/6) | 0% (0/6) | n/a | n/a | n/a | n/a | n/a |

Definitions:

- *Recall@5*: share of expected sources found in the top 5 chunks (a document-level label is found by any chunk from that document).
- *Stale text in top 5*: a `must_not_cite` source is among the chunks given to the model.
- *Answer cites stale source*: the answer's citations include a `must_not_cite` source. Citations are the sources of the answer: wordings that applied on the date.
- *Cites an ID not in context*: the model invented or altered a source ID.
