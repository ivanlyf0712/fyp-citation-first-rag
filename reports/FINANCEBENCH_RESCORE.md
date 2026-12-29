# FinanceBench scoring audit — numeric subset (30 Dec 2026)

The open set has 52 numeric-gold questions; 38 of them have a parsed document and cached answer. The other 56 of the 94 cached items were qualitative answers that merely mentioned a number (the old helper took the first number anywhere in the prose). Those 56 items are excluded; the old 94-item table was not a numeric-QA result.

The cached run is re-read here with the shown/withheld split restored. These are the same scores the old run produced for its numeric items; no new model answers are involved.

| outcome | numeric 38 |
|---|---|
| correct | 10 |
| withheld_correct | 14 |
| wrong_admitted | 5 |
| wrong_withheld | 9 |
| declined | 0 |
| rejected | 0 |

For comparison, the old 94-item table (18 correct, 20 withheld_correct, 49 wrong, 7 declined) mixed 56 qualitative answers into the numeric count. It must not be quoted as a numeric-QA result.

The parser fix matters for US filings: `$2,018 million` used to be deleted as the year 2018 (for example `financebench_id_01928`, whose gold is $2,018mn). 0.1% is the main-bank tolerance; FinanceBench golds are rounded (e.g. `$8.70` vs `8.738`), so report any tolerance change explicitly.


## Status

The cached answer text is a 200-character prefix, so it cannot be re-scored with the fixed parser without losing numbers after the prefix. The evaluator now stores full answers and applies the numeric-gold filter; rerun `scripts/financebench_eval.py` with the API key for the final external number.

