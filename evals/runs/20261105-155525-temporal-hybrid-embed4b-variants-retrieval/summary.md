# Evaluation run: 20261105-155525-temporal-hybrid-embed4b-variants-retrieval

**Pipeline:** `temporal-hybrid-embed4b`: Ablation: temporal with hybrid search with qwen3-embedding:4b instead of 0.6b.

- Models: `qwen3-embedding:4b` (df5bd2e3c74c)
- Git commit: `663eecbf6a` (uncommitted changes)
- Corpus: 848 chunks, fingerprint `03d906b40281a940`
- Dataset: variants, 78 items, sha256 `8d8fb1acf68b`
- Mode: retrieval only

> **Provisional.** 0 of 78 answer keys have been checked by a person. The rest are drafts, so these numbers can move when the keys are reviewed.

| Group | Items | Recall@5 | Hit@5 | Stale text in top 5 | Answer cites stale source | Answer cites expected source | Cites an ID not in context | Valid JSON | Median answer s |
|---|---|---|---|---|---|---|---|---|---|
| All | 78 | 0.68 | 91% (61/67) | 0% (0/57) | n/a | n/a | n/a | n/a | n/a |
| adversarial | 5 | 0.67 | 67% (2/3) | 0% (0/1) | n/a | n/a | n/a | n/a | n/a |
| calculation | 5 | 0.80 | 100% (5/5) | 0% (0/5) | n/a | n/a | n/a | n/a | n/a |
| date_extraction | 7 | 0.76 | 100% (7/7) | 0% (0/7) | n/a | n/a | n/a | n/a | n/a |
| should_abstain | 8 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| stable_rule | 5 | 0.90 | 100% (5/5) | 0% (0/2) | n/a | n/a | n/a | n/a | n/a |
| status | 4 | 0.54 | 100% (4/4) | n/a | n/a | n/a | n/a | n/a | n/a |
| temporal_trap | 40 | 0.68 | 87% (34/39) | 0% (0/40) | n/a | n/a | n/a | n/a | n/a |
| what_changed | 4 | 0.35 | 100% (4/4) | 0% (0/2) | n/a | n/a | n/a | n/a | n/a |
| split: dev | 42 | 0.66 | 86% (32/37) | 0% (0/33) | n/a | n/a | n/a | n/a | n/a |
| split: test | 36 | 0.71 | 97% (29/30) | 0% (0/24) | n/a | n/a | n/a | n/a | n/a |

Definitions:

- *Recall@5*: share of expected sources found in the top 5 chunks (a document-level label is found by any chunk from that document).
- *Stale text in top 5*: a `must_not_cite` source is among the chunks given to the model.
- *Answer cites stale source*: the answer's citations include a `must_not_cite` source. Citations are the sources of the answer: wordings that applied on the date.
- *Cites an ID not in context*: the model invented or altered a source ID.
