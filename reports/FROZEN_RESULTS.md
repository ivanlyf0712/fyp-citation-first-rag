# Frozen-bank results (29 December 2026 — 2 January 2027)

See [docs/FREEZE.md](../docs/FREEZE.md) for hashes and the scoring rule. "strict"
ignores codebook alternatives (PB02 Bank-level 11,385,354); "codebook" accepts
them.

| run | codebook correct | strict correct | wrong | rejected | declined | API error |
|---|---|---|---|---|---|---|
| v12 | 63 | 62 | 1 | 0 | 1 | 0 |
| frozen_run2 | 59 | 59 | 1 | 2 | 0 | 3 |
| frozen_run3 | 62 | 61 | 1 | 1 | 1 | 0 |
| frozen_run4 | 63 | 63 | 1 | 1 | 0 | 0 |
| v6bank (extractor fix) | 63 | 63 | 2 | 0 | 0 | 0 |
| v7bank (expression support) | 63 | 63 | 0 | 2 | 0 | 0 |
| v8bank (module split) | 64 | **63** | 1 | 0 | 0 | 0 |
| v9bank (final review controls) | 62 | 61 | 0 | 2 | 1 | 0 |

- **Frozen-protocol runs (first four): 59–63/65, mean 61.75; strict 59–63.**
  Run2 has 3 API errors (L04, L13, PA16), excluded from its score (59/62 scored).
- **All eight runs: 59–64/65, mean 62.4; strict 59–63, mean 61.9.** The controls
  after each refactor (63, 63, 64, 62) show no regression.
- The spread across runs is ±2–3 items. **Report the range, not a best run.**

## Per-item notes

- PB02: codebook-correct in v12, run3, v8bank and v9bank (Bank-level
  11,385,354, strict-wrong); Group 11,405,462 in run2, run4, v6bank, v7bank.
  Strict counts above use this rule.
- PB07: **not** flaky in a favourable direction: the model answers the Bank-level
  sum of the components (698,134,983) against the Group figure 700,438,320 —
  the same Bank-vs-Group ambiguity as PB02. Recorded in
  `results/individual_retries.jsonl` (PB05 correct, PB02 correct, L02 correct,
  PB07 wrong).
- L02/PB05 required a rerun in some runs (transient), all pass individually.
- MBK v9bank control (after the final review refactor): 62/65; misses are
  refusals — PA03 declined, PA06 and PA13 rejected — not wrong answers.

## Chart path end-to-end

Agent + `search_figures` + `read_chart` (vision) answered all five BOC chart
questions correctly (5/5), using the figure-label search and the vision tool — see
[CHART_AGENT.md](CHART_AGENT.md). The page-image arm with pooled CLIP scored
16/65 (ceiling 19/65); with tiled CLIP 31/65 (ceiling 35/65) — see
[PAGE_IMAGE_ARM_TILED.md](PAGE_IMAGE_ARM_TILED.md).

## Version 2 note

After the FinanceBench external run exposed FYxxxx/3M tokens read as numbers and
over-strict optional-computation failures, `answer_numbers` and the computation
check were fixed (docs/FREEZE.md, Version 2). Main bank rerun 63/65; the original
59–63 range refers to the pre-fix runs.

## Adjudication (30 Dec, v6 bank)

All 24 measure/scope flags accepted by the author; 11 period flags resolved by
rule. Only adjudication metadata was added to the bank (text/gold/citations
identical to v5), so the frozen runs still apply.

## Strict vs codebook

`scripts/score_agent.py` now prints both counts: codebook (alternatives accepted)
and strict (alternatives ignored). The table above is reported under both rules.
