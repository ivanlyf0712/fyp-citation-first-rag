# Scale — retrieval on the merged English corpus

Five English filings merged: **75,591 units** (Bohai, BOC HK, HSBC, MTR, CMB).
Same BM25 + bge-small + RRF as the per-document runs, no expansion or reranker
(those need a per-document index).

| set | n | BM25 value-R@5 | dense value-R@5 | RRF value-R@5 |
|---|---|---|---|---|
| label-derived | 31 | 0.00 | 0.06 | 0.06 |
| concept | 14 | 0.00 | 0.21 | 0.07 |
| paraphrase A | 19 | 0.05 | 0.00 | 0.05 |
| paraphrase B | 10 | 0.00 | 0.40 | 0.20 |

On the single Bohai filing the same retriever reaches about 0.9 for label-derived
questions. On the merged corpus it reaches **0.06**.

## Why it collapses

The questions do not name the company. In a corpus with five banks and a railway,
"what was the bank's net profit" has five plausible answers, and the retriever
returns whichever filing ranks highest. The number is right, the *company* is
wrong.

**This is entity scope at the document level** — the same failure as L3
(segment vs Group), one scale up. It is the cleanest demonstration that citation
correctness is a scope problem, not a string problem.

## What follows

- The deployed bench sets document scope by upload, so users do not see this.
- Cross-document questions need an **entity obligation**: either the question
  names the company or the interface offers a company filter. Entity-scoped
  queries on the merged corpus are the obvious next experiment — and a natural
  seventh obligation class for the sufficiency contract.
