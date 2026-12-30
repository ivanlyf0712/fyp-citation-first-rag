# Freeze — 29 December 2026

Frozen configuration for the final v5-bank numbers.
After this date the bank and the scorer are not edited; any edit bumps the version.

| file | sha256 |
|---|---|
| annotations/questions_bohai_65_v5.jsonl | `7f49a94e476831e3…` |
| annotations/questions_bohai_65_v6.jsonl | `08e512f87ac26bd4…` |
| annotations/questions_bohai_clean.jsonl | `d3d597dabd326d62…` |
| finrag/agent_rag.py | `98f20dbe14a8634e…` |
| finrag/prompts.py | `753a10eabe7c1786…` |
| finrag/lexicon.py | `cf149cdf507b878e…` |
| finrag/tools.py | `a4d0334209628262…` |
| finrag/verify.py | `44205fd9eeef0e08…` |
| finrag/sections.py | `2a60e467a2fe9b9e…` |
| finrag/kg.py | `7c57a8d84c7c9f95…` |
| finrag/obligations.py | `63b159b0998911ce…` |
| scripts/score_agent.py | `568f4226e58219e8…` |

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
