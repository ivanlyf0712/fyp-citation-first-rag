# FinanceBench (open subset) — external validation

Numeric questions with a downloaded document: 94; 58 documents parsed.

| outcome | count |
|---|---|
| correct | 12 |
| withheld_correct | 23 |
| wrong | 38 |
| rejected | 0 |
| declined | 21 |


## Dense index for the 63 FinanceBench documents (30 Dec)

Built bge-small indexes per document (63 caches; 306,526 units; 2 documents had
0 units: AMD_2015_10K, PEPSICO_2023Q1_EARNINGS). Re-ran the 94 numeric questions
with BM25 + dense + reranker:

| outcome | BM25 + reranker | + dense index |
|---|---|---|
| admitted correct | 12 | 12 |
| correct but withheld | 21 | 23 |
| wrong | 39 | 38 |
| declined | 25 | 21 |

The dense index does **not** change the picture: retrieval is not the main
bottleneck for FinanceBench. Verification remains over-strict (23 correct answers
withheld), and wrong stays ~38 — US 10-K structure, question style and the
agent's behaviour dominate. For the HKEX bank, dense retrieval is central
(paraphrase value-R@5 0.20→0.80); on these US filings it adds nothing.

The remaining withheld failures are mostly numbers not in the cited quotes
(rounding / scale variants such as 365.0 or 30.8 duplicated), i.e. an extractor
question more than a retrieval question.
