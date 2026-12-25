# Entity scope on the merged corpus

BM25 only, five English filings, 31 label-derived Bohai questions.

| variant | top-5 rows from the right filing | value-R@5 |
|---|---|---|
| question as written | 0.12 | 0.00 |
| with company name | 0.28 | 0.00 |
| filtered to the right filing | 1.00 | 0.58 |

The corpus is a mixed bag of bank and non-bank filings; without an entity the retriever has no reason to prefer Bohai's row.
