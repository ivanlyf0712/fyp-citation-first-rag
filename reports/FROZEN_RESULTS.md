# Frozen-bank results (29 Dec 2026)

See [docs/FREEZE.md](../docs/FREEZE.md) for hashes and the scoring rule. Three runs
of the v5 bank, same configuration; "strict" ignores codebook alternatives,
"codebook" accepts them (PB02 Bank-level 11,385,354).

| run | codebook correct | strict correct | wrong | rejected | declined | API error |
|---|---|---|---|---|---|---|
| v12 (before client retry bump) | 63 | 62 | 1 | 0 | 1 | 0 |
| frozen_run2 | 59 | 59 | 1 | 2 | 0 | 3 |
| frozen_run3 | 62 | 61 | 1 | 1 | 1 | 0 |
| frozen_run4 (current tree, hashes fixed) | 63 | 63 | 1 | 1 | 0 | 0 |
| v6bank (extractor fix, version 2) | 63 | 63 | 2 | 0 | 0 | 0 |
| v7bank (expressions, version 3) | 63 | 63 | 0 | 2 | 0 | 0 |
| v8bank (module split, version 4) | 64 | 64 | 1 | 0 | 0 | 0 |

- Codebook: **59–63/65 across four runs, mean 61.75 (0.950)**; strict: 59–63, mean 61.25 (0.942).
- Run2's three API errors (L04, L13, PA16) are excluded from the score; among
  scored items 59/62.
- The spread across runs is ±2–3 items. **Report the range, not 63/65.**

## Per-item notes

- PB02: answered Bank-level 11,385,354 in v12 and run3 (codebook-correct,
  strict-wrong), Group 11,405,462 in run2.
- PB07: **not** flaky in a favourable direction: the model answers the Bank-level
  sum of the components (698,134,983) against the Group figure 700,438,320 —
  the same Bank-vs-Group ambiguity as PB02. Recorded in
  `results/individual_retries.jsonl` (PB05 correct, PB02 correct, L02 correct,
  PB07 wrong).
- L02/PB05 required a rerun in some runs (transient), all pass individually.
- frozen_run4 (run from the current `cdb1847` tree after the freeze hashes were recomputed): 63/65, strict 63; misses L02 (rejected) and PB07 (wrong).

## Chart path end-to-end

Agent + `search_figures` + `read_chart` (vision) answered all five BOC chart
questions correctly (5/5), using the figure-label search and the vision tool — see
[CHART_AGENT.md](CHART_AGENT.md). The generic page-image arm (CLIP retrieval,
no figure search) scored 16/65; its retrieval ceiling was 19/65 at top-2 pages.


## Version 2 note

After the FinanceBench external run exposed FYxxxx/3M tokens read as numbers and
over-strict optional-computation failures, `answer_numbers` and the computation
check were fixed (see docs/FREEZE.md, Version 2). Main bank rerun 63/65; the
frozen v5-bank range 59-63 refers to Version 1.


## Adjudication (30 Dec, v6 bank)

All 24 measure/scope flags accepted by the author; 11 period flags resolved by
rule. Only adjudication metadata was added to the bank (text/gold/citations
identical to v5), so these four runs remain the frozen evidence.
