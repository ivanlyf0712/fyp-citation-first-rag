# Structured obligation judge vs construction labels

Judge: deepseek-chat, shown question, answer, quotes, column headers, locations. Construction label: admissible only for `sufficient`.

| condition | n | judge says inadmissible | deterministic rejects |
|---|---|---|---|
| sufficient | 65 | 31 | 2 |
| fabricated | 65 | 65 | 65 |
| wrong_year | 20 | 19 | 20 |
| wrong_scope | 25 | 23 | 25 |

`sufficient` should be *accepted* by both; the other three should be rejected. Per-obligation agreement follows.

| condition | support fail | period fail | scope fail | metric fail |
|---|---|---|---|---|
| sufficient | 0 | 0 | 0 | 10 |
| fabricated | 65 | 1 | 0 | 11 |
| wrong_year | 0 | 19 | 0 | 0 |
| wrong_scope | 0 | 0 | 23 | 0 |

## What the judge got wrong, and why

**31 of 65 sufficient cases were called inadmissible** by the judge while the
deterministic checks rejected only 2. The reasons split cleanly:

- **21 rejections with no obligation marked failed**: the question does not name
  a period ("What was the bank's net profit?") and the constructed answer is the
  terse "The figure was 5,255,815." The judge therefore refuses because the quote
  has two period columns and nothing says which one is claimed. This is a
  **construction artefact** — real answers say "in 2024" — but it also states an
  implicit contract the judge imposes: a period must be stated or assumed.
- **10 metric failures**: the judge is literal about labels — "provision coverage
  ratio" vs the row "Allowance coverage ratio", "return on average equity" vs
  "Weighted average return on net assets". Banking synonyms fail a string-reading
  judge.

On the other conditions the judge is strong: fabricated 65/65, wrong-year 19/20
(it missed one), wrong-scope 23/25 (missed two). It is a **conservative, literal
auditor**, not an oracle: high recall on violations, low tolerance for implicit
conventions. Two consequences for the instrument:

1. The paired cases must be written like real answers (state the period; explicit
   assumed-year rule in the prompt) before the judge's false-rejection rate means
   anything.
2. The judge's metric obligation needs the same semantic latitude that retrieval
   has (bank synonyms), or metric is measured as a string match with extra steps.
