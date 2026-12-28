# Plan vs current system (29 December 2026)

Original plan: the CAES9542 progress report of 30 November 2026, summarised in
[DIRECTION.md](DIRECTION.md). Current system: [SPEC.md](SPEC.md).

| original plan (from the report) | current state | evidence |
|---|---|---|
| Four verification levels: support, year column, scope, sufficiency | **All four exist**; L1–L3 are in the main loop, L4 is opt-in and over-refuses | paired benchmark; 175 cases; [JUDGE_OBLIGATIONS.md](../JUDGE_OBLIGATIONS.md) |
| **L3 scope check** (Dec 2026) | Built: typed graph (7,048 nodes / 14,701 edges), statement family, note topic, equity rule; captures segment/related-party and equity-scope errors | wrong-scope 0/25 accepted; v7 fixes |
| **Blind 30 with a second annotator** (Jan 2027) | Protocol + template written; not collected — **human dependency** | [BLIND_PROTOCOL.md](BLIND_PROTOCOL.md) |
| **Charts at query time** (Feb–Mar 2027) | Early: `read_chart` tool + vision model; figure captions are now attached so a chart can be found by search; crop localisation tested with oracle ids | [CHART_QUERY.md](../CHART_QUERY.md) 5/5 |
| **Page-image arm** | CLIP baseline only, not integrated | [BASELINE_PAGE.md](../BASELINE_PAGE.md) |
| Single filing (Bohai) | **88 filings, 17,430 pages, 574,430 units** | [CORPUS.md](../CORPUS.md) |
| "Baselines weaker except easy questions" | LlamaIndex default RAG, CitationQueryEngine, chunk RAG, CLIP, verification-off; **significant advantage on the cleaned bank** | [COMPARE_V2.md](../COMPARE_V2.md) |
| Selling point: evidence-sufficiency contracts | Positioned against the 2026 literature; **L2 cell matching is prior art** (Kaya 2026); the contract + cost is the claim | [POSITIONING.md](research/POSITIONING.md) |
| Question quality not planned | **Audited**: 35/65 flagged; codebook + 5 sourced gold corrections; clean subset | [AUDIT_QUESTION_BANK.md](../AUDIT_QUESTION_BANK.md), [CODEBOOK_SOURCES.md](CODEBOOK_SOURCES.md) |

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

## Still missing (plan → system)

- blind-30 questions (human);
- Bank-vs-Group decision for PB02: the Bank-level 11,385,354 is now an accepted alternative (score_answer takes alternatives); the remaining PB failures pass when re-run alone (transient).
- L4 obligation tuning (it costs 9/65 sufficient);
- page-image arm integration (CLIP only);
- fully automatic figure localisation (currently the crop is located by the
  known figure id in the test; caption linking is the first step toward search);
- second-annotator validation of the codebook.

## Timeline check (from the report)

December: scope check — **done**. January: interim + blind set — **blind set
outstanding**. February–March: query-time charts / page-image arm — **charts
early, page-image not integrated**. April: final — *on track for the system; the
blind set is the critical path.*
