# FinanceBench (open subset) — external validation

Numeric questions in the open set: 52; with a parsed document: 38 across 33 documents. Only questions whose gold answer is a single quantity are scored; prose gold answers have no single number to check.

| outcome | count |
|---|---|
| correct | 7 |
| withheld_correct | 15 |
| wrong_admitted | 8 |
| wrong_withheld | 8 |
| declined | 0 |
| rejected | 0 |
## Numeric subset — final live run (2 Jan 2027)

All 38 numeric-gold questions with a parsed document were run again with the
numeric filter, full answer storage and the shown/withheld split. The earlier
"cached run" table below was re-read from 200-character answer prefixes and is
superseded by this run (the rerun in the task list was done).

| outcome | count |
|---|---|
| admitted correct (shown) | **7** |
| correct but withheld | **15** |
| admitted wrong (shown) | **8** |
| wrong, withheld | **8** |
| declined / rejected | 0 |

Scoring rule: the evaluator matches any number in the answer to the gold. Under
the frozen bank's first-number rule the same answers give 6 correct, 6 correct
withheld, 9 wrong admitted, 17 wrong withheld. The difference is one item.

**Do not quote the old 94-item result** (18 correct, 20 withheld_correct, 49
wrong, 7 declined). It mixed 56 qualitative answers into the numeric count. The
earlier 38-item cached re-read (10/14/5/9) came from truncated answers and is
also superseded.

## Earlier cached re-read (superseded)

| outcome | count |
|---|---|
| admitted correct (shown) | 10 |
| withheld correct | 14 |
| admitted wrong (shown) | 5 |
| withheld wrong | 9 |
| declined | 0 |
| rejected | 0 |

That is: 10 admitted correct, 5 admitted wrong, 14 correct withheld, 9 wrong
withheld, over 38 numeric questions. The audit is in
[FINANCEBENCH_RESCORE.md](FINANCEBENCH_RESCORE.md); per-item rows are in
[results/financebench_rescore.jsonl](../results/financebench_rescore.jsonl).

**Do not quote the old 94-item result**