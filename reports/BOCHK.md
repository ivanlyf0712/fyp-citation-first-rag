# Agent results

- questions: 10
- units available: 9819
- cited the required unit: 2/10

| outcome | count |
|---|---|
| correct | 6 |
| wrong | 4 |
| rejected | 0 |
| declined | 0 |
| no_hit | 0 |

| qid | gold | answer | verdict | cited required | outcome |
|---|---|---|---|---|---|
| N01 | 39,118 | The bank's profit attributable to equity holders of the Company was HK | accepted | no | wrong |
| N03 | -17,494 | Operating expenses were HK$17,494 million in 2024, compared with HK$16 | accepted | no | correct |
| N04 | 25 | The cost-to-income ratio was 24.55% in 2024. | accepted | no | correct |
| N05 | 1 | The net interest margin was 1.46% in 2024, compared with 1.53% in 2023 | accepted | yes | correct |
| N06 | 52,334 | Net interest income was HK$52,334 million in 2024 (2023: HK$51,078 mil | accepted | no | correct |
| N09 | 22 | The total capital ratio was 22.00% at 31 December 2024 (2023: 21.18%). | accepted | no | correct |
| N10 | 4 | Basic earnings per share were HK$3.6162 in 2024, compared with HK$3.09 | accepted | yes | correct |
| N11 | 4,194,408 | Total assets were HK$3,868,783 million as at 31 December 2024. | accepted | no | wrong |
| N12 | 1,654,660 | Advances to customers were HK$1,676,886 million as at 31 December 2024 | accepted | no | wrong |
| N13 | 2,724,221 | Deposits from customers were HK$2,713,410 million at 31 December 2024  | accepted | no | wrong |

## Notes

- Parsed from `samples/bochk_annual_2024.pdf` (313 pages, 9,819 units) in
  **4 minutes** — about 0.8 s/page, six times faster than the Bohai filing.
- Questions were mapped automatically by `scripts/new_filing.py`, then reviewed.
  Two concepts had to be dropped because BOC wording differs (`operating income`
  begins "Net operating income before…"; impairment appears only inside other
  labels).
- The four failures are the familiar ones: one ambiguous metric (profit for the
  year vs profit attributable) and three **period/version** picks — the model
  quotes a neighbouring column or another statement's copy of the same balance.


## Current configuration (3 January 2027)

Re-run on the same 10 questions with the current pipeline (bge-small + BM25,
RRF, bge-reranker-base, sections, frozen prompt): **7/10 correct, 3 wrong,
0 rejected, 0 declined**; strict (alternatives ignored) 7/10. The three misses
are the same metric/version ambiguities: N01 "net profit" vs profit
attributable to equity holders; N12 advances-to-customers vs a neighbouring
balance; N13 deposits from customers vs a neighbouring balance. The earlier
6/10 run and this 7/10 run are both small-set results; the question set was
auto-mapped and reviewed. See `results/bochk_current.md`.
