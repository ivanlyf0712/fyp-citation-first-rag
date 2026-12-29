# Mechanical bank cleanup and re-evaluation

No human adjudication yet; only what could be done mechanically.

- 45 of 65 questions got an explicit "in 2024" appended (the gold is the
  current-year column, so the period is now stated).
- Items the auditor flagged **ambiguous in measure/scope** are kept but marked
  `clean=false`; 41 of 65 remain clean.
- 2 items marked `gold_suspect` (question wording contradicts the gold row).

## Re-evaluation (same pipeline, retry on empty gateway responses)

| set | n | correct | wrong | rejected | declined |
|---|---|---|---|---|---|
| all v2 | 65 | 51 (0.78) | 7 | 4 | 3 |
| **clean v2** | **41** | **34 (0.83)** | 1 | 3 | 3 |

Per-set on the clean set: L 21/22, concept 7/8, paraphrase A 3/3, paraphrase B 3/8.

- The empty-response retry in the client raised the v2 run from 44 to 51 correct
  — **that was a client/gateway artefact, not the model**; runs must state
  retries.
- Clean paraphrase A is only 3 questions (the rest were flagged ambiguous);
  paraphrase B (8 clean) remains the hardest at 3/8.

## Repeat and intervals

- Clean 41, repeat run: **32/41** (wrong 2, rejected 4, declined 3). Two runs:
  34 and 32 → mean 0.80, range 0.78–0.83; 95% bootstrap CI [0.71, 0.93] (n=41).
- All v2 (65): 51/65, 95% CI [0.68, 0.88].
- Interpretation: the two runs differ by 2 items; the clean-set point estimate is
  ~0.80 ± 0.11. Do not quote a single run without this range.
- The first clean run (34) and the failed earlier attempt: a DNS outage killed the
  first repeat; it was rerun after network returned.
