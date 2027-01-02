# Results — one frozen configuration

Every number below comes from this one setup. Nothing else in the repository is a
result; earlier files are in `results/history/`.

## Status — 28 December 2026

- **Question bank audit** (LLM item auditor + codebook): 35/65 items flagged
  (period 31, measure 24, scope 3). Mechanically cleaned bank: 45 questions got
  an explicit "in 2024"; 41/65 clean. Clean subset: 34/41 then 32/41.
- **v3 refinement** (find_row-first rule + synonyms): all 65 **56/65**, repeat 57/65; clean 41 **39/41** (per set: L 22/22, C 12/14, PA 15/19, PB 8/10).
- **v7 (table-context ranking)**: section/table-caption fixes, down-weighting
  interest-rate tables and unasked "gross" rows → **62/65 (0.95)**, zero wrong;
  per set L 22/22, C 14/14, PA 17/19, PB 9/10.
- **Codebook-sourced gold corrections** (HKEX/IFRS conventions; see CODEBOOK_SOURCES.md):
  five flagged rows corrected — default is the balance-sheet net line when "gross"
  is not asked, "after provisions" = net, "funding" = Interest expenses not
  "Changes in interest expense". **v4: 60/65 (0.92)**; per set L 22/22, C 12/14,
  PA 18/19, PB 8/10.
- **Comparison on the v2 bank (65 questions, explicit period)**: agent **53/65**,
  verification-off 55/65, chunk RAG 42/65, LlamaIndex default 38/65,
  LlamaIndex CitationQueryEngine 36/65, CLIP 20/65. McNemar vs agent:
  LlamaIndex p=0.005, chunk p=0.037, CitationQueryEngine p=0.002, CLIP <0.001,
  verification-off p=0.617. (On the earlier wording the LlamaIndex difference was
  not significant, p=0.31.) See [COMPARE_V2.md](reports/COMPARE_V2.md).
- **Structured judge** on paired cases: 168/175 agreement with construction
  labels; on natural answers without gold it cannot see wrong values
  (46/54 correct accepted, 9/11 wrong accepted).
- **Query-time chart arm**: 5/5 (vision reads the board chart per question);
  offline extraction 3/5. Oracle figure localisation.
- **Aggregate / rank / find-all** tools with computation-verified answers;
  smoke test 6/6.
- **Corpus**: 88 filings, 17,430 pages, 574,430 units.

## Unseen-30 (automated, 31 Dec 2026)

A fresh 30-question set generated evidence-first from rows not used in the bank,
with the gold read from the 2024 column through the parsed header
(`reports/UNSEEN30.md`): **22/30 correct** (5 wrong, 2 rejected, 1 declined) —
the honest out-of-sample estimate, below the tuned-bank 59–63/65. Part of the
gap is ambiguity in the generated questions; a human blind-30 is still the
final test. An earlier draft with a label-digit gold bug scored 18/30 and is
superseded.

## Configuration

| component | setting |
|---|---|
| corpus | `samples/bohai_bank_annual_2024.pdf`, 277 pages, **4,989 units** (rows + paragraphs) |
| retrieval | BM25 + `bge-small-en-v1.5`, fused with RRF, then `bge-reranker-base` over the top 30 |
| query expansion | one LLM rewrite call, plus deterministic finance synonyms (gross loans/deposits, impairment losses) |
| scope | every unit carries its page-heading section; Group-level questions weight primary statements 1.8× and notes 0.7× |
| model | `deepseek-chat`, temperature 0 |
| verification | every number must be in a cited quote; rows must hold it in the asked-for year's column; refusals counted separately |

## Accuracy — three runs each

| question set | correct | wrong | rejected | declined |
|---|---|---|---|---|
| concept-first (14) | 13, 12, 13 — **mean 12.7** | 0, 1, 0 | 0 | 1, 1, 1 |
| paraphrase (10) | 6, 7, 5 — **mean 6.0** | 2, 2, 2 | 0–1 | 1–3 |

Rates: concept-first **0.90**, paraphrase **0.60** overall.

**Corrected for question quality:** three of the ten paraphrase questions are
ambiguous (see [AUDIT.md](reports/AUDIT.md)). On the seven well-posed ones the three runs
score 6/7, 7/7, 4/7 — **mean 0.81**. Report both numbers; the gap is the
instrument, not the system.

The paraphrase set is weaker and noisier than earlier single runs suggested
(7–8/10). Three runs are the honest number; one run is not.

### Ten more fair paraphrases (balance sheet, p24)

A second fair set, written to reduce dependence on one batch of questions:

| run | correct | wrong | rejected | declined |
|---|---|---|---|---|
| 1 | 7 | 3 | 0 | 0 |
| 2 | 5 | 3 | 1 | 1 |
| 3 | 6 | 4 | 0 | 0 |

**Mean 6.0/10 (0.60)**. Combined with the earlier 19 (0.67), the fair-paraphrase
estimate over **29 questions is 0.65**, range 0.57–0.74 across runs.

### Model comparison (19 fair paraphrases, 2 runs each)

| model | correct | wrong |
|---|---|---|
| `deepseek-chat` | 12.7 (12, 14, 12, 12, 10) | 4–6 |
| `deepseek-reasoner` | **14.5** (15, 14) | **2** |

The reasoning model halves the wrong answers and gains ~2 questions. It is also
slower — a 19-question run takes ~3 minutes against ~40 seconds. Selection, not
reading, is where the smaller model was losing.

### Larger fair-paraphrase set (19 questions)

Added on 13 Nov to replace the 10-question set's tiny sample:

| run | correct | wrong | declined |
|---|---|---|---|
| 1 | 14 | 4 | 1 |
| 2 | 12 | 6 | 1 |
| 3 | 12 | 4 | 3 |

**Mean 12.7/19 = 0.67.** Lower than the 0.86 on the seven well-posed questions of
the old set, and a better estimate because the sample is larger. The failures are
the same class as before: lookalike rows ("gross" wording, neighbouring line
items), not invented numbers.

## A second English document

BOC Hong Kong Holdings 2024, 313 pages, 9,819 units, 10 machine-mapped questions
(reviewed): **6 correct, 4 wrong** — 0.60, against 0.86 on the concept set for
Bohai. The failures are the same class: one ambiguous metric and three
period/version picks. [BOCHK.md](reports/BOCHK.md).

## A second document (Chinese)

Tencent 2025, 282 pages, 10,052 units, 1,975 table rows. Retrieval of the 15
Chinese questions, by arm:

| arm | Recall@5 |
|---|---|
| BM25 (CJK bigrams) | 0.60 |
| dense (`bge-m3`) | 0.47 |
| RRF | **0.73** |

Indexing the header with each row was the difference: 0.20 → 0.73, because the
year is a column heading and matched nothing before. The agent answers 7 of 15,
with 4 wrong and 4 rejected. Detail in [TENCENT.md](reports/TENCENT.md).

## The verification ladder (controlled cases)

Cases built from real Bohai rows; counts are accepted/total under each level
([SUFFICIENCY_BENCH.md](reports/SUFFICIENCY_BENCH.md)).

| condition | L1 | +L2 | +L3 | +L4 |
|---|---|---|---|---|
| sufficient (true answer) | 65/65 | 65/65 | 65/65 | **56/65** |
| fabricated number | 0/65 | 0/65 | 0/65 | 0/65 |
| wrong year (real value, other column) | 20/20 | **0/20** | 0/20 | 0/20 |
| wrong scope (real value, note/segment) | 14/25 | 14/25 | **0/25** | 0/25 |

- L2 closes the wrong-year case; L3 closes the wrong-scope case; L1 closes fabrication.
- **L4 costs 9 of 65 sufficient answers** (14% over-refusal) while adding no
  extra rejection beyond L3 on this set — the price of the sufficiency contract,
  and the number a risk–coverage curve should report.
- **Nine label-derived questions are ambiguous**: "How did X compare with 2023?"
  carries the 2024 value as gold. They are skipped in the benchmark and recorded.

The ladder is the contribution in one table: each level closes one error class,
and the last one now has a measured cost.

## Charts

BOC's board-composition chart is read once by a vision model (32 values, all
correct), stored on the figure unit, and cited like any other evidence. Five
chart-only questions: **3/5** (3/4 once the ambiguous attendance question is
excluded), stable over three runs. [CHARTS.md](reports/CHARTS.md).

## Baseline: chunk RAG without verification

1,366 text chunks (700 chars), same model, same questions, same top-5 budget and
reranker — only the unit and the checks differ ([BASELINE_CHUNK.md](reports/BASELINE_CHUNK.md)).

| set | chunk RAG | citation-first |
|---|---|---|
| concept (14) | 12 correct, 2 wrong | 12 correct, 2 wrong |
| paraphrases (19) | 9 correct, **10 wrong** | 12.7 correct, 4–6 wrong |
| **evidence removed (14)** | **7 wrong, 4 declined** | **2 wrong, 12 refused** |
| page-image retrieval, CLIP (14 / 19) | 3 / 4 correct | 12 / 12.7 correct |
| LlamaIndex default RAG (14 / 19) | 9 / 11 correct | 12 / 12.7 correct |
| LlamaIndex CitationQueryEngine (14 / 19) | 10 / 12 correct | 12 / 12.7 correct |

So the baseline is not a straw man: it matches on easy questions and beats
nothing. The difference appears where it matters — paraphrase selection, and
answering when the evidence is gone.

## When the evidence is out of reach

Every unit carrying the answer removed — the permission case reduced to its
load-bearing part:

| outcome | count (of 14) |
|---|---|
| correct | 0 |
| **wrong** | **2** |
| rejected | 2 |
| declined | 10 |

The system refuses 12 of 14 times. Twice it answers from a lookalike row — a real
number, correctly cited, wrong for the question. **That is the completeness gap**:
nothing in the pipeline notices that the evidence it can see is insufficient.

## Cost

- ~4 s per question at four-way parallelism (~16 s single-threaded).
- One LLM expansion call per question; reranker loaded once (~1.1 GB).
- A 31-question run takes about 30 s; a 10-question run about 40 s including model load.

## Reproduce

```bash
cd 6-Code
python scripts/build_unit_corpus.py                 # once; cached per page
python scripts/score_agent.py --units annotations/corpus/units.jsonl \
    --semantic --rerank --sections --workers 4 \
    --questions annotations/questions_blind.jsonl --out results/frozen/concept.md
python scripts/restriction_eval.py                  # RESTRICTION.md
```

## What these numbers do not cover

- **One document.** Bohai Bank only.
- **Sets written by the author.** Concept-first is not blind.
- **Charts are not read.** Figure units carry captions; no vision model.
- **Permissions are simulated** by removing evidence, not enforced by an access
  model.
