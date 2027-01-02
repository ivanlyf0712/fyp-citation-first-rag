# Freeze — 29 December 2026

Frozen configuration for the final v5-bank numbers.
After this date the bank and the scorer are not edited; any edit bumps the version.

| file | sha256 |
|---|---|
| annotations/questions_bohai_65_v5.jsonl | `7f49a94e476831e3…` |
| annotations/questions_bohai_65_v6.jsonl | `08e512f87ac26bd4…` |
| annotations/questions_bohai_clean.jsonl | `d3d597dabd326d62…` |
| finrag/agent_rag.py | `eff1f476a52e50ad…` |
| finrag/prompts.py | `422b2a40e814def9…` |
| finrag/lexicon.py | `2a5d55ed2b1fb0e0…` |
| finrag/tools.py | `e016ad8346823185…` |
| finrag/verify.py | `e64547a3bd87fefe…` |
| finrag/sections.py | `2a60e467a2fe9b9e…` |
| finrag/kg.py | `7c57a8d84c7c9f95…` |
| finrag/obligations.py | `29bb506560dab03c…` |
| scripts/score_agent.py | `0deaee15f9f5b646…` |

Git commit: the v1 freeze was `cdb1847`; versions 2–5 changed the tree after it. The hashes above are the authority for the current version.

## Scoring rule
- Primary: first number of the answer is the claim; sustained if it matches the gold value or any `acceptable_alternatives` (value_matches, relative 0.1%).
- Report **both** the strict number (alternatives ignored) and the codebook number (alternatives accepted).
- Outcomes are separate: correct / wrong / rejected / declined. Rejected and declined are not errors.
- Repeats: run N times; report the range and per-item outcomes, never a single best run.

## Codebook alternatives in force
- PB02 ("the bank"): Bank-level 11,385,354 accepted alongside Group 11,405,462 (source: notes (a) Statement of financial position of the Bank).

## Known non-determinism
- Empty gateway responses are retried once; the forced final answer is retried once.
- Batch runs occasionally lose one question to a transient rejection; individual re-run is reported separately in results/individual_retries.jsonl.

## Results (three runs)

Four runs: 59–63/65 (codebook), mean 61.75; strict 59–63, mean 61.25. Run4 was executed from the current tree after the hashes were recomputed (63/65). See
[FROZEN_RESULTS.md](../reports/FROZEN_RESULTS.md). PB07 is a Bank-vs-Group ambiguity
(Bank-level component sum 698,134,983 vs Group 700,438,320), not flakiness.


## Version 2 — 30 Dec 2026 (extractor + optional computation)

`finrag/agent_rag.py` changed: `answer_numbers` now ignores fiscal years
(FY2018), quarters (Q2) and letter-suffixed tokens (3M); an invalid optional
`computation` is ignored rather than refused. Hashes above are recomputed for
this version. Main bank rerun: 63/65 (wrong PA14, PB07). FinanceBench rerun:
12 admitted correct, 21 correct withheld (was 39), 39 wrong, 25 declined.


## Version 3 — 30 Dec 2026 (derived-number expressions)

`finrag/agent_rag.py`: `computation` may now be an arithmetic expression over
cited unit values (`{"expr": "...", "vars": {"a": "U:…", ...}}`; safe AST
evaluator supporting + - * / **, sum/mean/min/max/abs). Extended ops: diff,
ratio, pct, pct_change, product. All operands must be cited; invalid optional
computations are ignored. Hashes above are recomputed for this version.
Main bank rerun: 63/65 (2 rejected, 0 wrong). FinanceBench: 18 admitted correct
(was 12), 20 withheld, 49 wrong, 7 declined.


## Version 4 — 30 Dec 2026 (module split, no behaviour change)

`agent_rag.py` was split into `prompts.py`, `lexicon.py`, `tools.py`, `verify.py`
and a thin loop module; all public names are re-exported from `agent_rag`.
Hashes above recomputed. Frozen-bank rerun after the split: 64/65 (1 wrong,
0 rejected, 0 declined). 70 tests pass, ruff clean.


## Version 5 — 30 Dec 2026 (US money-like years; FinanceBench scoring)

`finrag/verify.py`: `answer_numbers` keeps a year-like amount when it carries a
currency marker or magnitude word (`$2,018 million`), while bare years (`in
2024`, `FY2018`) are still ignored. This affects verification and scoring on US
filings. No main-bank answer contains such a token, so the frozen bank is
expected to be unchanged; it was not rerun in this session (no API key).
`finrag/prompts.py`, `finrag/lexicon.py`, `finrag/tools.py` and
`finrag/verify.py` are now in the hash table: the v4 split had left the actual
check code out. The FinanceBench evaluator separately now filters numeric gold
answers, stores full answers and splits admitted from withheld wrong answers;
see reports/FINANCEBENCH.md.


## Version 6 — 30 Dec 2026 (human adjudication, metadata only)

The author adjudicated the 24 measure/scope flags: **accepted** as valid
paraphrases under the codebook (see docs/ADJUDICATION.md); the 11 period-only
flags were resolved by rule. Decisions are recorded per item in
`annotations/questions_bohai_65_v6.jsonl` and in
`annotations/adjudication_2026-12-30.jsonl`. Question text, golds and citations
are **unchanged** from v5, so the four frozen runs (59–63/65) apply unchanged;
no rerun was needed.


## Version 5 addendum (2 Jan 2027)

Version 5 changed `answer_numbers` (US money-like years) and the FinanceBench
evaluator but was **not run** on the main bank at the time. The subsequent
control runs (v6bank 63, v7bank 63, v8bank 64, v9bank 62) cover the main bank
after that change; the four-run 59–63 range predates it.

## Version 7 — 2 January 2027 (final review fixes)

- `prompts.py` and `lexicon.py` gain the `from __future__ import annotations`
  convention; `tools.py` and `verify.py` share one `apply_operation` evaluator;
  `Tools.verification_context()` replaces the loop's reach into private fields.
- `score_agent.py` reports the strict (alternatives ignored) count next to the
  codebook count. Hashes above recomputed for this version.
- Control run on the v6 bank after these changes: **62/65** (0 wrong, 2 rejected,
  1 declined; strict 61). Ranges: eight runs 59–64, frozen protocol 59–63.
- FinanceBench numeric-gold subset re-run live: 7 admitted correct, 15 correct
  withheld, 8 wrong admitted, 8 wrong withheld (38 items).
- Unseen-30 regenerated with header-aligned 2024 gold: 22/30 (the earlier
  label-digit draft, 18/30, is superseded).


## Version 8 — 3 January 2027 (typed obligations; judge head-to-head; blind validator)

`finrag/obligations.py` now defines the tuple of obligations a question imposes
(`Obligations`: period, comparison, metric words, scope terms, unit terms) and
`extract_obligations()`, and L4 uses it. `verify_answer` returns the extracted
obligations with every result. No L1–L4 outcome changed: both the 175-case
sufficiency bench and the 190-case metric bench reproduce exactly (65/65,
56/65, 3/65, 60/60 etc.), 77 tests pass.

New evidence: the structured judge on the 190 metric cases rejects 3/65
sufficient, 65/65 easy wrong-metric and 56/60 hard — stronger than the L4 metric
rule (9/65, 62/65, 0/60); L4 is a prototype/trade-off, not the novelty. The BOC
HK 10-question second filing now scores 7/10 under the current configuration
(6/10 before). A blind-set validator (`scripts/validate_blind_set.py`) turns a
filled sheet into a question file only if all 30 rows check out.

Hashes above recomputed for this version.
