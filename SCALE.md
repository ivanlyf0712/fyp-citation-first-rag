# Scale — what happens to retrieval on a bigger corpus

The merged English corpus: **47,272 units from five filings** (Bohai, BOC HK, HSBC,
MTR, CMB). Same BM25 + bge-small + RRF as the per-document runs, no expansion or
reranker (those need a frozen per-document index).

| set | n | BM25 value-R@5 | dense value-R@5 | RRF value-R@5 |
|---|---|---|---|---|
| label-derived | 31 | 0.13 | 0.10 | 0.10 |
| concept | 14 | 0.07 | 0.36 | 0.14 |
| paraphrase A | 19 | 0.11 | 0.00 | 0.11 |
| paraphrase B | 10 | 0.10 | 0.50 | 0.30 |

## Why it collapses

The questions do not name the company. In a corpus with five banks and an
exchange, "What was the bank's net profit?" has five plausible answers, and
retrieval returns the rows of whoever ranks highest. On the single Bohai filing
the same retriever reaches 0.9.

**This is entity scope at the document level.** It is the same failure as L3
(segment vs Group), one scale up: the number is right, the company is wrong.

## What follows

- In the deployed bench, the document is chosen by the upload, so document scope is
  fixed; no regression for users.
- For a corpus, questions need a **document/entity scope** obligation (e.g.
  "Bohai Bank" in the question, or a selected company filter). This is a further
  obligation class for the sufficiency contract, and a natural next experiment:
  entity-scoped queries on the merged corpus.
