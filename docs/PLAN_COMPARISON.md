# Plan vs current system (29 December 2026)

Original plan: the CAES9542 progress report of 30 November 2026, summarised in
[DIRECTION.md](DIRECTION.md). Current system: [SPEC.md](SPEC.md).

| original plan (from the report) | current state | evidence |
|---|---|---|
| Four verification levels: support, year column, scope, sufficiency | **L1–L3 built and measured; L4 prototype** (metric rule: 62/65 wrong-metric refused, 9/65 sufficient refused; hard negatives missed) | 175 paired cases + 125 metric cases; [SUFFICIENCY_BENCH.md](../reports/SUFFICIENCY_BENCH.md), [OBLIGATION_BENCH.md](../reports/OBLIGATION_BENCH.md), [JUDGE_OBLIGATIONS.md](../reports/JUDGE_OBLIGATIONS.md) |
| **L3 scope check** (Dec 2026) | Built: typed graph (7,048 nodes / 14,701 edges), statement family, note topic, equity rule; captures segment/related-party and equity-scope errors | wrong-scope 0/25 accepted; v7 fixes |
| **Blind 30 with a second annotator** (Jan 2027) | Protocol + template written; not collected — **human dependency** | [BLIND_PROTOCOL.md](BLIND_PROTOCOL.md) |
| **Charts at query time** (Feb–Mar 2027) | `read_chart` tool + vision model; automatic localisation via `search_figures` (labels printed inside the figure): gold figure top-1 4/5, top-2 5/5. Agent end-to-end 5/5 with no oracle id. Local Qwen 3B reads the top crop 4/5 (V05 top-1 is the logo). CLIP pixels alone 3/5 top-1 | [CHART_QUERY.md](../reports/CHART_QUERY.md), [CHART_AGENT.md](../reports/CHART_AGENT.md), [CHART_AUTO.md](../reports/CHART_AUTO.md), [FIGURE_PIXELS.md](../reports/FIGURE_PIXELS.md) |
| **Page-image arm** | Pooled CLIP baseline 16/65 (retrieval ceiling 19/65 top-2); tiling the page 3x3 lifts the ceiling to 35/65 top-2 with the same CLIP weights and no OCR; the reading arm has not been rerun on the tiled retriever | [BASELINE_PAGE.md](../reports/BASELINE_PAGE.md), [PAGE_PIXELS.md](../reports/PAGE_PIXELS.md) |
| Single filing (Bohai) | **88 filings, 17,430 pages, 574,430 units** | [CORPUS.md](../reports/CORPUS.md) |
| "Baselines weaker except easy questions" | LlamaIndex default RAG, CitationQueryEngine, chunk RAG, CLIP, verification-off; **significant advantage on the cleaned bank** | [COMPARE_V2.md](../reports/COMPARE_V2.md) |
| Selling point: evidence-sufficiency contracts | **Re-audited 2 Jan 2027**: the defensible new claim is answer-level obligation admission with **reporting scope**; sufficiency is the frontier, not the result | [POSITIONING.md](research/POSITIONING.md), [NOVELTY_AUDIT.md](research/NOVELTY_AUDIT.md) |
| Question quality not planned | **Audited**: 35/65 flagged; codebook + 5 sourced gold corrections; clean subset | [AUDIT_QUESTION_BANK.md](../reports/AUDIT_QUESTION_BANK.md), [CODEBOOK_SOURCES.md](CODEBOOK_SOURCES.md) |

## What this round refined in the program

1. **Spec written** ([SPEC.md](SPEC.md)) — current data model, ranking weights,
   agent protocol, verification rules, evaluation assets, results.
2. **Chart discoverability**: figures had the quote `[figure]` (no text), so the
   agent could never find one to call `read_chart` on. `Tools` now attaches the
   caption line above each figure (e.g. "An analysis of the Board's composition
   …") → BM25 can find the figure and the tool can read it.
3. **Fixed ranking from the audit**: interest-rate/average-balance tables
   ×0.35, "Gross …" labels ×0.5, pledged-assets rows ×0.4, equity-scope rule
   narrowed (a page cross-reference had marked whole pages as equity).
4. **Chart localisation** ([CHART_AUTO.md](../reports/CHART_AUTO.md)): a figure now has
   its own BM25 index over the labels printed inside its box. In the general
   index a chart is never found (its few label words lose to thousands of body
   words); label search puts the gold figure first on 4/5 questions and top-2
   on 5/5, so `read_chart` no longer needs an oracle unit id. Figure captions
   are a fallback. Pixel-level CLIP on the crops gets 3/5
   ([FIGURE_PIXELS.md](../reports/FIGURE_PIXELS.md)): the labels are text-layer, so
   pixels are the fallback for image-only charts, not the primary localiser.

## Still missing (plan → system)

- blind-30 questions (human);
- **head-to-head against the verified prior art** (FinGround-style claim verifier,
  Jev/Sufficient-Context-style judge, Kaya cell engine) — required before the
  novelty claim is a capability claim, see [NOVELTY_AUDIT.md](research/NOVELTY_AUDIT.md);
- L4 obligation tuning (metric measured: 62/65 easy wrong-metric refused but
  60/60 hard missed; 9/65 sufficient refused);
- page-image arm is now measured on the tiled retriever (31/65), but it is a
  baseline, not part of the answer path;
- image-only charts (no text-layer labels): the pixel localiser is weak
  (CLIP 3/5 top-1) even though page tiling helps; pixel retrieval is measured in
  [FIGURE_PIXELS.md](../reports/FIGURE_PIXELS.md) and [PAGE_PIXELS.md](../reports/PAGE_PIXELS.md);
- second-annotator validation of the codebook.

## Timeline check (from the report)

December: scope check — **done**. January: interim + blind set — **blind set
outstanding**. February–March: query-time charts / page-image arm — **charts
early, tiled page-image baseline measured**. April: final — *blind set and the
head-to-head against prior art are the critical path.*
