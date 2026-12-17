# Evaluation run: 20261217-213224-pasalkini-variants

**Pipeline:** `pasalkini`: The answer pipeline: the model classifies the question and rules read its date; date-aware hybrid search plus the articles the question names; the model picks quotes, code checks them, and the model answers from those passages alone; code states an article's status, severance and PKWT compensation, and what a court ruling changed.

- Models: `qwen3-embedding:0.6b` (ac6da0dfba84), `qwen3.5:4b` (2a654d98e6fb)
- Git commit: `ddce5f0dde` (uncommitted changes)
- Corpus: 1525 chunks, fingerprint `7cc74994f21feeab`
- Dataset: variants, 78 items, sha256 `8d8fb1acf68b`
- Mode: retrieval and answers

> **Provisional.** 0 of 78 answer keys have been checked by a person. The rest are drafts, so these numbers can move when the keys are reviewed.

**Headline:** on temporal-trap questions, the answer cited a source that did not apply on the question's date in 0% (0/40) of the questions that have forbidden sources labelled.

| Group | Items | Recall@5 | Hit@5 | Stale text in top 5 | Answer cites stale source | Answer cites expected source | Cites an ID not in context | Valid JSON | Median answer s |
|---|---|---|---|---|---|---|---|---|---|
| All | 78 | 0.90 | 99% (66/67) | 4% (2/57) | 0% (0/57) | 97% (65/67) | 0% (0/67) | 100% (78/78) | 1.9 |
| adversarial | 5 | 1.00 | 100% (3/3) | 100% (1/1) | 0% (0/1) | 67% (2/3) | 0% (0/3) | 100% (5/5) | 5.6 |
| calculation | 5 | 1.00 | 100% (5/5) | 0% (0/5) | 0% (0/5) | 100% (5/5) | 0% (0/5) | 100% (5/5) | 2.0 |
| date_extraction | 7 | 0.90 | 100% (7/7) | 14% (1/7) | 0% (0/7) | 100% (7/7) | 0% (0/7) | 100% (7/7) | 5.2 |
| should_abstain | 8 | n/a | n/a | n/a | n/a | n/a | n/a | 100% (8/8) | 0.5 |
| stable_rule | 5 | 0.90 | 100% (5/5) | 0% (0/2) | 0% (0/2) | 100% (5/5) | 0% (0/5) | 100% (5/5) | 5.7 |
| status | 4 | 0.88 | 100% (4/4) | n/a | n/a | 100% (4/4) | 0% (0/4) | 100% (4/4) | 0.5 |
| temporal_trap | 40 | 0.92 | 100% (39/39) | 0% (0/40) | 0% (0/40) | 100% (39/39) | 0% (0/39) | 100% (40/40) | 0.5 |
| what_changed | 4 | 0.45 | 75% (3/4) | 0% (0/2) | 0% (0/2) | 75% (3/4) | 0% (0/4) | 100% (4/4) | 7.2 |
| split: dev | 42 | 0.92 | 100% (37/37) | 0% (0/33) | 0% (0/33) | 100% (37/37) | 0% (0/37) | 100% (42/42) | 1.9 |
| split: test | 36 | 0.87 | 97% (29/30) | 8% (2/24) | 0% (0/24) | 93% (28/30) | 0% (0/30) | 100% (36/36) | 2.0 |

Answer pipeline:

| Group | Abstained correctly | Intent correct | Date from question correct | Citations pass first try | Repaired | Citations dropped | Answer grounded first try | Answer shown ungrounded | Cut-off pick read | Read again in full | Earlier wording shown unasked |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All | 100% (78/78) | 99% (70/71) | 100% (10/10) | 97% (31/32) | 3% (1/32) | 0% (0/32) | 100% (32/32) | 0% (0/32) | 0% (0/32) | 0% (0/32) | 1% (1/70) |
| adversarial | 100% (5/5) | 80% (4/5) | n/a | 100% (3/3) | 0% (0/3) | 0% (0/3) | 100% (3/3) | 0% (0/3) | 0% (0/3) | 0% (0/3) | 0% (0/5) |
| calculation | 100% (5/5) | 100% (5/5) | 100% (3/3) | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0% (0/5) |
| date_extraction | 100% (7/7) | n/a | 100% (7/7) | 100% (5/5) | 0% (0/5) | 0% (0/5) | 100% (5/5) | 0% (0/5) | 0% (0/5) | 0% (0/5) | 14% (1/7) |
| should_abstain | 100% (8/8) | 100% (8/8) | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0% (0/8) |
| stable_rule | 100% (5/5) | 100% (5/5) | n/a | 100% (5/5) | 0% (0/5) | 0% (0/5) | 100% (5/5) | 0% (0/5) | 0% (0/5) | 0% (0/5) | 0% (0/5) |
| status | 100% (4/4) | 100% (4/4) | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| temporal_trap | 100% (40/40) | 100% (40/40) | n/a | 93% (14/15) | 7% (1/15) | 0% (0/15) | 100% (15/15) | 0% (0/15) | 0% (0/15) | 0% (0/15) | 0% (0/40) |
| what_changed | 100% (4/4) | 100% (4/4) | n/a | 100% (4/4) | 0% (0/4) | 0% (0/4) | 100% (4/4) | 0% (0/4) | 0% (0/4) | 0% (0/4) | n/a |
| split: dev | 100% (42/42) | 100% (38/38) | 100% (5/5) | 100% (17/17) | 0% (0/17) | 0% (0/17) | 100% (17/17) | 0% (0/17) | 0% (0/17) | 0% (0/17) | 0% (0/38) |
| split: test | 100% (36/36) | 97% (32/33) | 100% (5/5) | 93% (14/15) | 7% (1/15) | 0% (0/15) | 100% (15/15) | 0% (0/15) | 0% (0/15) | 0% (0/15) | 3% (1/32) |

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
