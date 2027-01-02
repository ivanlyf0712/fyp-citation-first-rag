# SPEC — citation-first verification over financial documents

*Current specification, 29 December 2026. Supersedes `docs/PROJECT_SPEC.md`
(13 November 2026) and the archived `docs/SPEC.md`. The direction document is
[DIRECTION.md](DIRECTION.md); the plan comparison is [PLAN_COMPARISON.md](PLAN_COMPARISON.md).*

## 1. Claim

An answer is admitted only when its **cited evidence covers the obligations the
question imposes** — number support (L1), the period's column (L2), the
statement/note scope (L3) and, as an extension, obligation sufficiency (L4).
The contribution is the contract as a set of deterministic post-hoc checks, the
paired benchmark that measures false acceptance per class and the coverage cost
of refusing, and a system that runs it. **Status (2 Jan 2027): L1–L3 are built
and measured; L4 (sufficiency) is a prototype. The newly audited predicate is
reporting scope; the novelty and prior-art boundaries are in
[research/NOVELTY_AUDIT.md](research/NOVELTY_AUDIT.md).**

## 2. Pipeline

```
PDF ─► Docling (layout, tables) ─┐
  └──► PyMuPDF (words, boxes)   ─┴──► units ─► retrieval ─► agent ─► verification ─► shown / refused
                                       §3        §5         §6        §7
```

Corpus: **88 filings, 17,430 pages, 574,430 units** (English + Chinese).

## 3. Unit model

`unit_id, doc, page, channel (text|table|figure), quote, numbers, bbox, source,
section, context, note_topic, statement_kind, table_caption`

- `section`: nearest heading above; `(Unit: RMB'000)`-style lines are excluded.
- `context`: nearest major heading (statement family / notes family).
- `note_topic`: nearest numbered note title (e.g. "47 RELATED PARTIES").
- `statement_kind`: income | balance | cashflow | equity | notes, from the page's text.
- `table_caption`: "The following table sets forth …" line above the row.
- Figure units receive the caption line above them (so a chart can be found and
  read by `read_chart`).
- Knowledge graph (7,048 nodes / 14,701 edges on Bohai): documents,
  statements, notes, tables, units, metrics; `scope_of`, `scope_problems`.

## 4. Verification ladder (§7 defines rules)

| level | check | kind |
|---|---|---|
| L1 | every number in the answer appears in a cited quote (scale/sign-tolerant) | deterministic |
| L2 | the cited row holds it in the column of the asked year | deterministic |
| L3 | the row's statement/note scope matches the question (Group vs segment, equity statement, related party) | deterministic |
| L4 (opt-in) | obligation coverage: period, operands for comparison/ratio, metric naming | deterministic, prototype |

## 5. Retrieval

- BM25 (CJK bigrams) + dense `bge-small-en-v1.5`; RRF fusion; `bge-reranker-base`.
- `search_expanded` rewrites the question once into up to three report-style
  queries (HyDE/label views were tried and **hurt**; reverted).
- Ranking weights: primary-statement scope ×1.8 / notes ×0.7 for Group-like
  questions; interest-rate/average-balance tables ×0.35 for non-rate questions;
  "Gross …" labels ×0.5 unless the question says gross; pledged-assets rows ×0.4
  for non-pledge questions.
- `find_row` matches the label alone, preferring the label with fewest extra
  words (e.g. "Operating income" beats "Other operating income").
- No re-indexing needed for weights.

## 6. Agent protocol

DeepSeek `deepseek-chat`, temperature 0, max 6 tool calls. One JSON object per
turn. Tools: `search_bm25`, `search_semantic`, `search_expanded`, `search_figures`,
`read_unit`, `read_table`, `related_rows`, `unit_scope`, `find_row`, `aggregate`,
`find_all`, `rank_rows`, `read_chart`. `search_figures` is its own BM25 index over
the labels printed inside figure boxes; the general index does not find a chart.
When a vision reader is configured, the prompt adds the search_figures →
read_chart sequence; text-only runs keep the original prompt.

Answer object:

```json
{"answer": "…", "citations": ["U:…"],
 "computation": {"op": "sum", "unit_ids": ["U:…", "U:…"]}}
```

`computation` is optional; when present the verifier recomputes the operation
over the cited units, requires every operand to be cited, and requires the
answer to state the result. The final answer is retried once when the model
replies with prose instead of JSON; an empty gateway response is retried once
in the client.

## 7. Verification rules

- L1: extract numbers (dates, ages, years removed); accept if within 0.1%
  relative after ×1/×1e3/×1e6 scaling; computed values from `computation` are
  allowed and the answer must contain them.
- L2: when the question names a year, read the header and check the cited row's
  cell in that column; skip when the header/cells do not align (skips are not counted
  yet).
- L3 (kg.scope_problems): a segment/related-party note row needs a scope word in
  the question ("segment", "related", "subsidiary", …); an equity-statement row
  needs an equity word — and the row must genuinely be equity evidence (section,
  context or note), which fixed a page cross-reference false positive.
- L4 (obligations.py, opt-in): year column, two operands for comparison/ratio
  questions when the claimed result is not already in a quote, metric overlap
  with the cited row.
- Refusal: any failure withholds the answer and names the failed obligation.
- `score_answer`: correct / wrong / rejected / declined, never merged.

## 8. Evaluation assets

- **Bank v6**: 65 questions (22 label-derived, 14 concept, 19 paraphrase A,
  10 paraphrase B); 41 "clean" after the audit; v4 applied five gold corrections
  from sourced definitions, v5 rewrote one ambiguous question, and v6 records the
  human adjudication (24 measure/scope flags accepted, 11 period flags resolved
  by rule; text and golds unchanged from v5).
- **Audit**: LLM item auditor flagged 35/65 (period 31, measure 24, scope 3);
  the codebook is in [BANK_PROTOCOL.md](BANK_PROTOCOL.md) and sourced definitions
  in [CODEBOOK_SOURCES.md](CODEBOOK_SOURCES.md).
- **Paired benchmark**: sufficient, fabricated, wrong-year, wrong-scope (175
  cases); L1 closes fabrication 65/65, L2 wrong-year 20/20, L3 wrong-scope 25/25,
  L4 costs 9/65 sufficient answers. A metric-obligation bench (125 cases:
  wrong value in the right year/scope) shows the prototype metric rule catches
  62/65 easy and 0/60 hard cases; semantic sufficiency remains open
  (reports/OBLIGATION_BENCH.md). On the same 190 cases the structured judge
  rejects 3/65 sufficient, 65/65 easy and 56/60 hard (reports/OBLIGATION_BENCH_JUDGE.md);
  the judge is stronger than the L4 metric rule, so L4 is not the novelty.
  Prompt approximations of the published verifiers on the 175-case ladder:
  FinGround-style claim support rejects 10/20 wrong-year and 0/25 wrong-scope
  (Jev-style 3/20 and 2/25), while the deterministic L2/L3 reject 20/20 and
  25/25; a structured obligation judge reaches 19/20 and 23/25
  (reports/MODEL_VERIFIER_BENCH.md).
- **Structured obligation judge**: 168/175 agreement with construction labels
  after conventions; on natural answers without a reference it cannot see wrong
  values (46/54 correct accepted, 9/11 wrong accepted).
- **Baselines**: LlamaIndex default RAG, LlamaIndex CitationQueryEngine, chunk
  RAG, CLIP page-image, verification-off agent.
- **Blind 30**: protocol + template written, not yet collected (human).
- **Automated unseen-30**: 30 questions generated evidence-first from rows not
  used by the bank, 2024-column gold through the parsed header, with a
  well-posedness gate; 22/30 correct. It is a stress test, not a substitute for
  the human blind set (reports/UNSEEN30.md).
- **FinanceBench**: 63 US filings parsed (306,526 units); numeric-gold subset
  38 items: 7 admitted correct, 15 correct withheld, 8 wrong admitted,
  8 wrong withheld (final live run; reports/FINANCEBENCH.md).

## 9. Results snapshot (29 Dec 2026)

| measurement | value |
|---|---|
| v6 bank, agent (frozen runs) | **59–63/65 across four frozen runs, mean 61.75**; strict mean 61.25; per-set best L 22/22, C 14/14, PA 19/19, PB 8/10; run2 has 3 API errors; post-refactor controls scored 63–64 |
| unseen-30 (automated) | **22/30** correct (5 wrong, 2 rejected, 1 declined) |
| clean-41 subset | 39/41 (v3), 38/41 (v7 repeat) |
| paired benchmark | fabrication 0 accepted; wrong-year 0/20; wrong-scope 0/25; L4 cost 9/65 |
| v2-bank comparison | agent 53/65 vs LlamaIndex 38, CitationQueryEngine 36, chunk 42, CLIP 20; McNemar vs LlamaIndex p=0.005 |
| judge on same v2 answers | judge-correct 53 (agent) / 36 (LlamaIndex); faithful 65/65 vs 32/65 |
| multi-filing auto questions | 528 across 88 filings, 280 correct (53%) |
| chart query arm | 5/5 with vision on the oracle crop (offline extraction 3/5); automatic localisation top-1 4/5, top-2 5/5; local Qwen 3B 4/5 on the top crop |
| chart questions end-to-end | **5/5** with agent + search_figures + read_chart (figure-label search, no oracle id) |
| page-image arm | 16/65 pooled -> **31/65** tiled 3x3 (gold-page ceiling 19/65 -> 35/65 top-2) |
| ops queries | 6/6 (3 sums, 2 ranks, 1 find-all) |

## 10. Commands

```
python scripts/build_unit_corpus.py --pdf samples/… --out annotations/corpus/…
python scripts/score_agent.py --units annotations/corpus/units.jsonl --semantic \
  --rerank --sections --questions annotations/questions_bohai_65_v6.jsonl
python scripts/compare_systems.py --system llamaindex --questions … --tag _v2
python scripts/judge_obligations.py
python scripts/ops_eval.py
python scripts/chart_query_eval.py
python scripts/chart_auto_eval.py --vision local    # automatic localisation
python scripts/chart_agent_eval.py                  # needs DEEPSEEK_API_KEY
python scripts/figure_pixel_eval.py
python scripts/page_pixel_eval.py
python scripts/audit_bank.py
pytest -q
```

## 11. Tests and limits

75 tests. Limits: one filing for the main claim; question bank partly
author-written; Bank-vs-Group ambiguity unresolved for PB02; L4 over-refuses;
blind set absent; chart labels come from the PDF text layer (image-only charts
have a weak pixel localiser); page-image arm is a baseline only; table parsing
(Docling) is the floor for L2.
