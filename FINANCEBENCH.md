# FinanceBench (open subset) — external validation

Numeric questions with a downloaded document: 97; 60 documents parsed.

| outcome | count |
|---|---|
| correct | 6 |
| withheld_correct | 39 |
| wrong | 46 |
| rejected | 0 |
| declined | 6 |

## Reading

97 numeric FinanceBench questions have both a downloaded document and a parsed
unit file (63 of 84 PDFs parsed; 306,526 units).

- **Admitted and correct: 6.** **Correct but withheld: 39.** **Wrong: 46.**
  **Declined: 6.**
- The withholding failures are mostly extractor strictness on US filings:
  - 21 "numbers not in cited quotes": answer prose says "FY2018" and "3M",
    which `answer_numbers` reads as numbers 2018 and 3 — no cited quote holds them
    (the HKEX bank rarely writes FYxxxx or 3M).
  - 9 "computation invalid": answers add a computation block for arithmetic over
    uncited operands.
  - 7 have no failure text (declined/no citation path).
- Of the 46 wrong answers most are genuine domain gaps: US 10-K structure, BM25
  only (no dense index or reranker weights for these documents), question style.

This is the external-validation signal: the verification layer is **right to be
strict but currently over-strict for US filing conventions**, and retrieval for
the new 63 documents is weaker (BM25 + reranker only, no dense index). Fixes are
concrete: strip fiscal-year tokens (FY2018, Q2 2023) and company-name digits from
`answer_numbers`, treat an invalid optional computation as absent, build a dense
index for the FinanceBench units.
