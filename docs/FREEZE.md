# Freeze — 29 December 2026

Frozen configuration for the final v5-bank numbers.
After this date the bank and the scorer are not edited; any edit bumps the version.

| file | sha256 |
|---|---|
| annotations/questions_bohai_65_v5.jsonl | `7f49a94e476831e3…` |
| annotations/questions_bohai_clean.jsonl | `d3d597dabd326d62…` |
| finrag/agent_rag.py | `8dc7c59210f99d02…` |
| finrag/sections.py | `2a60e467a2fe9b9e…` |
| finrag/kg.py | `7c57a8d84c7c9f95…` |
| finrag/obligations.py | `63b159b0998911ce…` |
| scripts/score_agent.py | `2a2920dd5e0ca6e0…` |

Git commit: see the commit that adds this file.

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

59–63/65 (codebook), mean 61.3; strict 59–62, mean 60.7. See
[FROZEN_RESULTS.md](../FROZEN_RESULTS.md). PB07 is a Bank-vs-Group ambiguity
(Bank-level component sum 698,134,983 vs Group 700,438,320), not flakiness.
