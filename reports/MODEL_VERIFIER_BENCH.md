# Model-verifier baselines on the paired cases (3 January 2027)

Prompt approximations, not the published code: `claim_support` is a
FinGround-style claim-support verifier; `jev_style` a Same-Number/Jev-style
question-aware source-support verifier. Both use `deepseek-chat`, temperature 0.
The structured obligation judge is the prompt from JUDGE_OBLIGATIONS.
Counts are *rejected*; `sufficient` should be accepted, every other
condition rejected.

## 175-case ladder bench

| condition | n | claim_support | jev_style | structured judge | det L3 | det L4 |
|---|---|---|---|---|---|---|
| sufficient | 65 | 3/65 | 6/65 | 4/65 | 2/65 | 11/65 |
| fabricated | 65 | 65/65 | 65/65 | 65/65 | 65/65 | 65/65 |
| wrong_year | 20 | 10/20 | 3/20 | 19/20 | 20/20 | 20/20 |
| wrong_scope | 25 | 0/25 | 2/25 | 23/25 | 25/25 | 25/25 |

## 190-case metric bench

| condition | n | claim_support | jev_style | structured judge | det L3 | det L4 |
|---|---|---|---|---|---|---|
| sufficient | 65 | 1/65 | 5/65 | 3/65 | 0/65 | 9/65 |
| wrong_metric_easy | 65 | 64/65 | 65/65 | 65/65 | 0/65 | 62/65 |
| wrong_metric_hard | 60 | 53/60 | 56/60 | 56/60 | 0/60 | 0/60 |

`claim_support` judges whether the claims are supported by the cited
evidence, not whether the evidence answers the question — the
FinGround-style baseline. `jev_style` is question-aware. The
deterministic rows are the gate at L1+L2+L3 and +L4.
The same cases can be read as false admission (1 - rejected/n) and
refusal of sufficient evidence (rejected on the sufficient rows).
