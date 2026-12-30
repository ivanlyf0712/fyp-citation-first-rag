# Human adjudication sheet (30 Dec 2026)

The automated item audit flagged 35/65 items. Eleven were period-only (no year
named) and are already resolved in v5 by appending "in 2024". Five golds were
corrected from sourced definitions (C11, C12, PA02, PA08, PA09) and PA19 was
rewritten. The table below lists the 24 measure/scope flags for the human
adjudication. Proposed resolution: **A** = accept the question as a valid
paraphrase under the codebook (banking synonym / default scope); **R** = rewrite
the question to the auditor's wording (then gold unchanged).

| # | qid | question (v5) | gold | proposal | decision |
|---|---|---|---|---|---|
| 1 | C07 | provision coverage ratio | 155.19 | A (HKMA synonym: allowance coverage) | accept |
| 2 | C09 | earnings per share | 0.24 | A (basic EPS) | accept |
| 3 | C11 | loans and advances to customers | 925,361,742 | A (net default, codebook-sourced) | accept |
| 4 | C12 | customer deposits | 1,067,561,795 | A (deposits from customers) | accept |
| 5 | C13 | return on average equity | 4.44 | A (return on net assets = ROE) | accept |
| 6 | C14 | impairment charge | -9,659,819 | A (impairment losses on assets) | accept |
| 7 | PA02 | pay for its funding | -39,339,375 | A (interest expenses; gold corrected) | accept |
| 8 | PA03 | fee income before costs | 3,995,271 | A (fee and commission income) | accept |
| 9 | PA04 | fee business after fees and costs | 2,974,059 | A (net fee and commission income) | accept |
| 10 | PA05 | what did the bank owe in total | 1,733,717,300 | A (total liabilities) | accept |
| 11 | PA06 | shareholders' stake | 110,124,828 | A (total equity) | accept |
| 12 | PA08 | lend out after provisions | 925,361,742 | A (net loans; "after provisions") | accept |
| 13 | PA09 | customers keep with the bank | 1,067,561,795 | A (deposits from customers) | accept |
| 14 | PA10 | earn on assets, as % | 0.29 | A (average return on total assets) | accept |
| 15 | PA11 | earn on shareholders' money, as % | 4.44 | A (weighted average return on net assets) | accept |
| 16 | PA12 | profit per share | 0.24 | A (basic EPS) | accept |
| 17 | PA13 | interest spread on loans | 1.12 | A (net interest spread) | accept |
| 18 | PA14 | set aside for credit losses | -9,659,819 | A (impairment losses on assets) | accept |
| 19 | PA15 | workforce cost line | 5,954,876 | A (staff costs) | accept |
| 20 | PA16 | operating income including fees | 25,481,589 | A (operating income) | accept |
| 21 | PA17 | tax paid on profit | -77,215 | A (income tax expense) | accept |
| 22 | PA19 | total comprehensive income | 5,675,967 | A (already rewritten) | accept |
| 23 | PB01 | cash with the central bank at year end | 148,162,149 | A (cash and deposits with the central bank) | accept |
| 24 | PB10 | property and equipment worth | 3,217,544 | A (net book value) | accept |

Reply with the decision per number (e.g. "accept all", or "rewrite 5, 13, 17,
rest accept"). Accepted items stay in the bank; rewritten items take the
auditor's wording. After the reply the decisions are written into the bank's
`adjudication` field, the bank version and `docs/FREEZE.md` are bumped, and the
frozen runs are rerun if any question text changed.


## Outcome (30 Dec 2026)

All 24 items **accepted** by the author as valid paraphrases under the codebook
(banking synonyms / accounting defaults). Decisions recorded in
`annotations/questions_bohai_65_v6.jsonl` (`adjudication` field) and
`annotations/adjudication_2026-12-30.jsonl`. The 11 period-only flags were
resolved by the v5 rule (year appended). Question text, gold and citations are
unchanged from v5; the frozen runs remain valid.
