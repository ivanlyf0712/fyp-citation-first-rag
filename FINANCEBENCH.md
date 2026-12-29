# FinanceBench (open subset) — external validation

Numeric questions with a downloaded document: 97; 60 documents parsed.

| outcome | count |
|---|---|
| correct | 12 |
| withheld_correct | 21 |
| wrong | 39 |
| rejected | 0 |
| declined | 25 |


## After the extractor fix (Version 2)

| outcome | before | after |
|---|---|---|
| admitted correct | 6 | **12** |
| correct but withheld | 39 | **21** |
| wrong | 46 | 39 |
| declined | 6 | 25 |

Fiscal-year and company-name tokens no longer count as unsupported numbers, and
an invalid optional computation is ignored. Admitted correct doubled; the extra
declines are answers that, after removing those tokens, no longer state a
numeric claim (the evidence was genuinely missing on retrieval).
