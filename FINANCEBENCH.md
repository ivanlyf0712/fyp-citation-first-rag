# FinanceBench (open subset) — external validation

Numeric questions with a downloaded document: 94; 58 documents parsed.

| outcome | count |
|---|---|
| correct | 18 |
| withheld_correct | 20 |
| wrong | 49 |
| rejected | 0 |
| declined | 7 |


## Version 3: derived-number expressions (30 Dec)

The withheld answers are mostly *computed* numbers (growth %, margins, ratios,
percentage-point differences). The agent can now declare
`{"expr": "100 * (b - a) / a", "vars": {"a": "U:…", "b": "U:…"}}` over cited units;
the verifier evaluates it (safe AST: + - * / **, sum/mean/min/max/abs) and admits
the computed value.

| outcome | BM25 + dense | + derived expressions |
|---|---|---|
| admitted correct | 12 | **18** |
| correct but withheld | 23 | 20 |
| wrong | 38 | 49 |
| declined | 21 | 7 |

Admitted correct rises (12→18) and withheld falls slightly (23→20), but wrong
rises (38→49) and declines fall (21→7): the prompt change makes the agent answer
more, and more of those answers are wrong. Net effect on FinanceBench is mixed;
the main bank is unchanged (63/65, 2 rejected, 0 wrong).
