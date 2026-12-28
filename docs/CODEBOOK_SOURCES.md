# Codebook sources (secondary corpus)

The flagged items needed authoritative definitions, not more model runs. These
are the sources and the resulting rules.

## 1. Gross / net loans and deposits

- **Net loans definition (HKEX-listed bank footnote):** "Net loans and advances
  to customers = total loans and advances to customers + accrued interest on
  loans and advances to customers − provision for impairment of loans and
  advances to customers" — [HKEX filing, 2021](https://www1.hkexnews.hk/listedco/listconews/sehk/2021/0330/2021033001918.pdf).
- **Gross advances are "before impairment allowances"** — e.g. "Gross advances
  and other accounts before impairment allowances" ([BOC Hong Kong 2024 report](https://www.bochk.com/dam/bochk/an/2025/20250326a_en.pdf));
  "stated gross of any impairment allowances" ([OCBC Hong Kong annual report](https://www.ocbc.com.hk/iwov-resources/hk/ocbc/gbc/pdf/E_OCBCWH%202015%20Annual%20Report.pdf)).
- **Convention:** when a question does not say "gross", the balance-sheet line
  ("Loans and advances to customers", "Deposits from customers") is the default
  answer; "after provisions / after allowances / net" means the net line.
- BOC's own footnote also warns that "Deposits from customers include structured
  deposits reported as financial liabilities at fair value through profit or
  loss" — which is exactly why "gross deposits from customers" differs.

## 2. Coverage ratios

- HKMA: the **provision coverage ratio** is "total provisions to classified
  loans" ([HKMA Annual Report 2024](https://www.hkma.gov.hk/media/eng/publication-and-research/annual-report/2024/13_Economic_and_Financial_Environment.pdf);
  [HKMA speech, Aug 2025](https://www.hkma.gov.hk/eng/news-and-media/insight/2025/08/20250813/)).
- Banks label it differently ("allowance coverage ratio" at BOC Hong Kong,
  "provision coverage ratio" in mainland reports). Treat as synonyms **only** if
  the filing's own footnote agrees; do not substitute a different ratio
  (allowance/gross loans is not coverage).

## 3. Variance tables are not levels

"Changes in interest expense" is an attribution/variance table (volume, rate,
mix). A question asking "what did the bank pay for its funding" needs the
**Interest expenses** level row, not the change. (IFRS 9 disclosures use "gross
carrying amount" and "allowance for ECL" separately — [HSBC filing](https://www.sec.gov/Archives/edgar/data/1089113/000108911326000010/hsbc-20251231.htm).)

## 4. Period default

If no period is named, the current reporting period (first numeric column) is
intended. State it explicitly in the question when possible.

## 5. Benchmark-construction practice (secondary)

- **FinanceBench** recruited 20 finance-qualified annotators, with screening
  tests, onboarding and training; evidence strings were extracted **verbatim**
  from the source PDFs ([paper](https://arxiv.org/abs/2311.11944)).
- **SWE-bench Verified** human-validated 500 items for clarity, correctness and
  solvability ([link](https://www.swebench.com/verified.html)).
- **BetterBench** 46 lifecycle best practices for benchmarks ([link](https://arxiv.org/abs/2411.12990)).

## Applied in code (5 gold corrections)

| qid | old gold (row) | corrected gold (row) | rule |
|---|---|---|---|
| C11 | 936,490,691 Gross loans and advances to customers | 925,361,742 Net loans and advances to customers | default is the balance-sheet line (net) when "gross" is not asked |
| PA08 | 936,490,691 Gross loans... | 925,361,742 Net loans... | "after provisions" = net |
| C12 | 1,046,088,795 Gross deposits from customers | 1,067,561,795 Deposits from customers | default deposits line; BOC footnote: this includes structured deposits |
| PA09 | 1,046,088,795 Gross deposits... | 1,067,561,795 Deposits from customers | same |
| PA02 | 510,692 Changes in interest expense | 39,339,375 Interest expenses | variance table is not the level |

Everything else flagged stays flagged for the human queue.
