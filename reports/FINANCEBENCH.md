# FinanceBench (open subset) — external validation

Open set: 150 questions, 84 source documents. **52** questions have a numeric
gold answer (the whole gold answer is one quantity such as `$8.70`, `1.9%`,
`0.66`); 98 have a prose gold answer. **38** of the 52 numeric questions have a
parsed document in this run (58 documents parsed in total).

## Numeric subset — cached run

The first evaluator took the first number anywhere in a gold answer, so it
scored 94 items, 56 of them qualitative. It also lumped withheld wrong answers
with admitted ones. Re-read on the numeric subset only, with the
shown/withheld split restored:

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

**Do not quote the old 94-item result** (18 correct, 20 withheld_correct, 49
wrong, 7 declined). It mixed 56 qualitative answers into the numeric count and
put withheld wrong answers in the same `wrong` bucket. The earlier 12→18
admitted-correct table below was measured on that mixed set.

## What changed (30 Dec 2026)

- **Numeric-gold filter**: only a gold answer that is one quantity is scored
  (`finrag/financebench.py`). The old helper took the first number in a prose
  answer.
- **Money vs year**: `answer_numbers` now keeps `$2,018 million` as a quantity
  instead of deleting it as the year 2018. This affects both verification and
  scoring on US filings.
- **Shown/withheld split**: outcomes are `correct`, `withheld_correct`,
  `wrong_admitted`, `wrong_withheld`, `declined`, `rejected`.
- **Full answers stored**: the cached run stored 200-character answer prefixes,
  so it cannot be re-scored exactly with the fixed parser. A rerun is required.
- **Rerun**: `python scripts/financebench_eval.py` (needs `DEEPSEEK_API_KEY`)
  writes this file and `results/financebench_eval.jsonl` with the final numbers.
- **Tolerance**: 0.1% is the main-bank rule. FinanceBench golds are rounded
  (`$8.70` vs `8.738`); report a tolerance sensitivity if that rule changes.

## Version 3 feature: derived-number expressions (30 Dec) — superseded table

The withheld answers are mostly computed numbers (growth %, margins, ratios,
percentage-point differences). The agent can declare
`{"expr": "100 * (b - a) / a", "vars": {"a": "U:…", "b": "U:…"}}` over cited
units; the verifier evaluates it (safe AST: + - * / **, sum/mean/min/max/abs)
and admits the computed value.

The table below was measured on the old 94-item mixed set. It is kept for the
history of the feature, not as a result:

| outcome | BM25 + dense | + derived expressions |
|---|---|---|
| admitted correct | 12 | **18** |
| correct but withheld | 23 | 20 |
| wrong | 38 | 49 |
| declined | 21 | 7 |

On that set admitted correct rose (12→18) while wrong rose (38→49). The main
bank was unchanged (63/65, 2 rejected, 0 wrong). The numeric-subset rerun is
needed before deciding whether the expression feature is kept.
