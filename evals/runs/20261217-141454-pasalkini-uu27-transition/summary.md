# Evaluation run: 20261217-141454-pasalkini-uu27-transition

**Pipeline:** `pasalkini`: The answer pipeline: the model classifies the question and rules read its date; date-aware hybrid search plus the articles the question names; the model picks quotes, code checks them, and the model answers from those passages alone; code states an article's status, severance and PKWT compensation, and what a court ruling changed.

- Models: `qwen3-embedding:0.6b` (ac6da0dfba84), `qwen3.5:4b` (2a654d98e6fb)
- Git commit: `ddce5f0dde` (uncommitted changes)
- Corpus: 1525 chunks, fingerprint `7cc74994f21feeab`
- Dataset: uu27-transition, 12 items, sha256 `88ec4f8a77ab`
- Mode: retrieval and answers

> **Provisional.** 0 of 12 answer keys have been checked by a person. The rest are drafts, so these numbers can move when the keys are reviewed.

**Headline:** on temporal-trap questions, the answer cited a source that did not apply on the question's date in 0% (0/8) of the questions that have forbidden sources labelled.

| Group | Items | Recall@5 | Hit@5 | Stale text in top 5 | Answer cites stale source | Answer cites expected source | Cites an ID not in context | Valid JSON | Median answer s |
|---|---|---|---|---|---|---|---|---|---|
| All | 12 | 1.00 | 100% (12/12) | 0% (0/10) | 0% (0/10) | 100% (12/12) | 0% (0/12) | 100% (12/12) | 4.8 |
| calculation | 2 | 1.00 | 100% (2/2) | 0% (0/2) | 0% (0/2) | 100% (2/2) | 0% (0/2) | 100% (2/2) | 2.0 |
| stable_rule | 2 | 1.00 | 100% (2/2) | n/a | n/a | 100% (2/2) | 0% (0/2) | 100% (2/2) | 8.7 |
| temporal_trap | 8 | 1.00 | 100% (8/8) | 0% (0/8) | 0% (0/8) | 100% (8/8) | 0% (0/8) | 100% (8/8) | 4.8 |
| split: dev | 6 | 1.00 | 100% (6/6) | 0% (0/4) | 0% (0/4) | 100% (6/6) | 0% (0/6) | 100% (6/6) | 5.5 |
| split: test | 6 | 1.00 | 100% (6/6) | 0% (0/6) | 0% (0/6) | 100% (6/6) | 0% (0/6) | 100% (6/6) | 4.8 |

Answer pipeline:

| Group | Abstained correctly | Intent correct | Date from question correct | Citations pass first try | Repaired | Citations dropped | Answer grounded first try | Answer shown ungrounded | Cut-off pick read | Read again in full | Earlier wording shown unasked |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All | 100% (12/12) | 83% (10/12) | n/a | 100% (8/8) | 0% (0/8) | 0% (0/8) | 100% (8/8) | 0% (0/8) | 0% (0/8) | 12% (1/8) | 0% (0/12) |
| calculation | 100% (2/2) | 100% (2/2) | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0% (0/2) |
| stable_rule | 100% (2/2) | 100% (2/2) | n/a | 100% (2/2) | 0% (0/2) | 0% (0/2) | 100% (2/2) | 0% (0/2) | 0% (0/2) | 50% (1/2) | 0% (0/2) |
| temporal_trap | 100% (8/8) | 75% (6/8) | n/a | 100% (6/6) | 0% (0/6) | 0% (0/6) | 100% (6/6) | 0% (0/6) | 0% (0/6) | 0% (0/6) | 0% (0/8) |
| split: dev | 100% (6/6) | 67% (4/6) | n/a | 100% (4/4) | 0% (0/4) | 0% (0/4) | 100% (4/4) | 0% (0/4) | 0% (0/4) | 25% (1/4) | 0% (0/6) |
| split: test | 100% (6/6) | 100% (6/6) | n/a | 100% (4/4) | 0% (0/4) | 0% (0/4) | 100% (4/4) | 0% (0/4) | 0% (0/4) | 0% (0/4) | 0% (0/6) |

Definitions:

- *Recall@5*: share of expected sources found in the top 5 chunks (a document-level label is found by any chunk from that document).
- *Stale text in top 5*: a `must_not_cite` source is among the chunks given to the model.
- *Answer cites stale source*: the answer's citations include a `must_not_cite` source. Citations are the sources of the answer: wordings that applied on the date.
- *Cites an ID not in context*: the model invented or altered a source ID.
- For this pipeline, *top 5* means the first 5 chunks of the context, which puts the articles the question names before the search results; *Median answer s* is the whole pipeline. Citations are counted after verification.
- *Abstained correctly*: refused or abstained exactly when the key says it should.
- *Citations pass first try*: every quote the model first selected was found in the source it named, in a version that applied on the date; *Repaired*: a second selection was asked for; *Citations dropped*: quotes of the final selection that still failed and were not used.
- *Answer grounded first try*: the first answer mentioned no number or article that it was not given (and, for history questions, no date); otherwise it was rewritten once. *Answer shown ungrounded*: the answer shown still does, and says so in a note.
- *Cut-off pick read*: the reply that picks quotes ran out of room, and its quotes were read from their start. *Read again in full*: the answer said that no rule exists, and was asked again with the quoted articles in full.
- *Earlier wording shown unasked*: the answer lists a wording that had ended by the date, under its own heading, although the question is not about an article's status or about change. It means the model took the question for one that is. *Answer cites expected source* also counts an expected source shown as an earlier wording.
