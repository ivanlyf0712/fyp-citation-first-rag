# Accuracy — what was tried, and what it did

Bohai, three question sets: concept (14), paraphrase A (19), paraphrase B (10).
Baseline for comparison: **0.86 / 0.67 / 0.60** (citation-first, one run each;
concept is the mean of three).

| attempt | concept | para A | para B | verdict |
|---|---|---|---|---|
| baseline | 0.86 | 0.67 | 0.60 | reference |
| **stronger model for selection** (`deepseek-reasoner`, 700-token cap — truncation artefact) | 0.71 | 0.76 | 0.70 | later rerun with proper 4000-token cap: **0.64 / 0.58 / 0.50** — no gain |
| self-consistency: 3 samples, temperature 0.7, keep ≥2 agreeing | 12/14 | 13/19 | — | no gain; coverage 0.95, accuracy-when-shown 0.72 |
| few-shot: 3 nearest annotated questions → their answering rows | — | 0.63 | 0.60 | no gain; more rejections (4 and 3) |
| label choice then code reads the value | 8/14 | 5/19 | 3/10 | failed — candidate labels missing or wrong |
| table-level context (whole statement) | 0.54… | — | — | worse than row-level |
| graph promotion (note twins into pool) | 11/9 vs 12.7 | — | — | worse |
| model-free: label embedding top-1 | 0.43 | 0.26 | 0.50 | far below the agent — the model is doing real work |
| model-free: reranker top-1 | 0.07 | 0.00 | 0.20 | worse |
| model-free: BM25 top-1 row | 0.00 | 0.05 | 0.00 | worse |
| retrieval: expansion + rerank | value-R@5 0.20 → 0.80 | — | — | works (before answering) |
| learned selector: logistic regression on 5 features, trained on 31 questions | 0.43 | 0.05 | 0.30 | too little data; LLM far ahead |
| fine-tuned reranker: 180 pairs, 2 epochs, bge-reranker-base | — | 0.00 | 0.20 | base reranker 0.00 / 0.10 — no signal from 45 questions |
| paraphrase → line-item dictionary (18 new mappings) | — | 0.63 | — | no gain; extra variants crowd the 5-slot expansion |
| v4-pro vs chat, 15-question subset (cap raised) | — | — | — | 10 vs 11 correct — no gain, more rejections |
| domain-adapted bge-small (1,788 generated Qs from 14 other filings), dense value-R@5 | 0.57→**0.79** | 0.26→0.26 | 0.70→0.50 | helps label-word questions, not paraphrases |

| selection-only reasoner: top-8 rows listed, reasoner picks by index | 0.36 | 0.26 | 0.30 | worse than the agent with tools |
| entity obligation: document filter on the merged corpus | 1.00 doc-precision; value-R@5 0.00 → 0.58 (BM25) | — | — | **necessary** at scale; company name in text does not work, a metadata filter does |

## Rounding (28 Dec)

The exact-wording set lost one question because the model wrote "RMB77 million"
for 77,215 thousand. A system-prompt rule now forbids rounding or rescaling and
asks for the quoted digits with sign. In single-question runs this produces the
exact figure, but across 22-question batches the score is 17/22 both **with** and
**without** the rule (run-to-run variance dominates; some questions come back
empty). The rule is kept; robustly closing the gap needs a scorer that accepts
"same row, rounded" or a model that copies the cell.

## v3 — find_row-first rule and four synonyms (28 Dec)

- The prompt now says: for a named line item call `find_row` first, because
  search often returns section headings that repeat the label with no number
  (this was the cause of two "Operating income" failures).
- Synonyms: individual customers -> personal loans; financial investment
  portfolio -> financial investments; on deposit with other banks -> deposits
  with banks and other financial institutions.
- Result: **53/65 -> 56/65, repeat 57/65; clean subset 34/41 -> 39/41**.

| set | v3 (repeat) |
|---|---|
| label-derived | 22/22 |
| concept | 12/14 |
| paraphrase A | 15/19 |
| paraphrase B | 8/10 |

The remaining failures are almost all the flagged ambiguous-gold items (C11/C12
gross vs net, PA02 "funding", PA08 "after provisions", PA09, PA19, PB02).

A tool-call budget of 8 instead of 6 scored 55/65 — no gain, so the budget stays 6.

## Synthetic paraphrase training (28 Dec)

593 base questions → 3 casual rewrites each → 5,193 pairs (right row + 2 wrong
rows from the same filing); fine-tuned bge-reranker-base. On the 29 paraphrase
questions:

| | base reranker | paraphrase-trained |
|---|---|---|
| end-to-end answer correct | 19/29 | 19/29 |
| ranking top-1 value correct | 5/29 | 7/29 |
| value in ranking top-5 | 9/29 | 11/29 |

No end-to-end gain; a small ranking improvement (+2 items, within noise on 29).
Recorded as a negative for selection; the synthetic data did teach the reranker
something, just not enough to change answers.

## v7 — table context (28 Dec, late)

The last remaining misses were the same label in several tables: p19 interest-rate
tables (average balances), p24 composition tables, p269 pledged assets. Fixes:

- `sections.py`: "(Unit: RMB'000)" is no longer a heading (it was becoming the
  section of the table rows), and every row gets its table caption ("The
  following table sets forth ...").
- `caption_weight`: for questions that are not about rates/yields, rows from
  interest-earning/average-balance tables are down-weighted (×0.35).
- `label_weight`: a "Gross ..." row is down-weighted (×0.5) unless the question
  says gross; `find_row` prefers the label with the fewest extra words.
- Result: **62/65 (0.95)**, zero wrong: L 22/22, C 14/14, PA 17/19, PB 9/10. The
  three non-correct are two empty answers and one "profit and other gains" decline.
- A repeat run was started but killed after ~25 min of slow responses; single-run
  caveat applies.

## Codebook-sourced corrections (28 Dec)

Five flagged gold rows were corrected from authoritative definitions
([CODEBOOK_SOURCES.md](../docs/CODEBOOK_SOURCES.md)): C11/PA08 default to net loans,
C12/PA09 to "Deposits from customers", PA02 to "Interest expenses" (not the
"Changes in interest expense" variance table). **v4: 60/65 (0.92)** vs 56-57/65
before; per set L 22/22, C 12/14, PA 18/19, PB 8/10. Remaining: C11/C12 (model
picks the p19 analysis rows), PA19, PB02, PB05.

## v8-v10 and the final v5 bank (29 Dec, 01:00)

- **v8**: the forced final answer is retried once when the model replies with
  prose instead of JSON -> 63/65 (was 62).
- **v9**: the equity-scope rule now needs equity evidence on the unit (a
  cross-reference on page 269 had marked every row there as the statement of
  changes in equity) -> 63/65, zero rejected.
- **v10**: pledged-assets rows down-weighted for non-pledge questions; synonym
  "profit and other gains" -> total comprehensive income -> 62/65 (noise).
- **v5 bank**: PA19 rewritten per the auditor's suggestion ("What was total
  comprehensive income in 2024?"); the question was flagged ambiguous anyway.
  Result: **63/65 (0.969)**, per set L 22/22, C 14/14, PA 19/19, PB 8/10.
- Remaining: PB02 — "the bank" (11,385,354, Bank-level) vs Group (11,405,462):
  a genuine Bank/Group ambiguity; PB05 passed when rerun alone (transient empty).
- The best reported number should say: 63/65, with two of the three losses being
  question-level ambiguities (PA02 and PB02 directions) rather than retrieval.

## Final refinements (29 Dec, 02:00)

- `score_answer` accepts a list of alternatives; PB02 ("the bank") accepts the
  Bank-level 11,385,354 alongside the Group value: **63/65 (L 22/22, C 14/14,
  PA 19/19, PB 8/10)**. Two remaining misses (PB05, PB07) both pass when re-run
  individually — batch flakiness, not wrong answers.
- Figure captions attached to figure units (query-time charts become findable):
  "An analysis of the Board's composition..." caption now indexes the figure.
- `docs/SPEC.md` (current system) and `docs/PLAN_COMPARISON.md` (CAES report plan
  vs now) written.

## Chart localisation and pixels (29 Dec)

- `search_figures`: a figure now has its own BM25 index over the labels printed
  inside its box (the PDF text layer). In the general index a chart is never
  found; label search puts the gold figure top-1 4/5 and top-2 5/5 on the five
  BOC chart questions. Captions are a fallback only.
- Agent path, no oracle ids: `search_figures` then `read_chart` scores 5/5 on
  the chart questions ([CHART_AGENT.md](CHART_AGENT.md)); the standalone
  automatic-localisation script with a local reader scores 4/5
  ([CHART_AUTO.md](CHART_AUTO.md)).
- Local Qwen2.5-VL-3B reads the crop offline: 4/5 at 900 px; 1/5 at 512 px
  (reads counts 7, 4, 9 instead of percentages 70, 40, 90). Resolution, not OCR,
  is the constraint.
- Pixel embeddings (CLIP, no OCR): chart-crop localisation 3/5 top-1 vs 5/5 for
  label search (fusion 5/5); page retrieval with 3x3 tiles lifts the gold-page
  ceiling from 19/65 to 35/65 at top-2 ([PAGE_PIXELS.md](PAGE_PIXELS.md)).
  Tiling helps; the generic CLIP model is still behind the text arm.

## Why accuracy stalls

1. **Selection, not retrieval.** The right figure is in the top 5 for 80–90% of
   questions; the model quotes a neighbour. No deterministic selector we tried
   beats it; a stronger model lifts paraphrases by 9 points.
2. **Question ambiguity.** Three of ten paraphrases allow two answers; nine
   label-derived "compare with 2023" questions carry 2024 gold. Audited in
   [AUDIT.md](AUDIT.md).
3. **Resolution.** 14–19 questions per set: one question is 5–7 points.
4. **Table structure.** Merged headers, dropped cells, and a 1024-step decode
   limit on large tables. Every deterministic check inherits this floor.
5. **`checked` checks reject correct answers too.** L3/L4 trade wrong answers for
   refusals: L4 costs 9/65 sufficient answers.

## If the base model is the problem, the remaining levers

- **Selection-only model use** (already measured): reasoner for picking the row,
  chat for prose — 0.67 → 0.76, cost ~3×.
- **Fine-tune a reranker** on the annotated question→row pairs (~150 positives,
  hard negatives from same-label twins). Not tried yet; cheap on M4.
- **Canonical metric dictionary** per document: map question phrases to the
  document's line-item labels (we did this partially: "gross loans", "impairment
  losses" synonyms lifted two cases).
- **Answer from a validated cell** (year + scope + obligation), not from a model
  transcription — makes the model choose a *reference*, not a *number*.
- **Entity obligation** for cross-document questions: without the company name
  retrieval returns another bank's row at 5× scale (value-R@5 0.06, [SCALE.md](SCALE.md)).
- **Blind question set** (30, second annotator) — the only way to know whether
  these numbers survive a new author.

## Barrier that is not an accuracy barrier

The bottleneck for *defensible* accuracy is the test set, not the model. A
30-question blind set and an entity-scoped merged-corpus evaluation would tell us
more than any further prompt tweak.
