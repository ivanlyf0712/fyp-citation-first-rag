# Metric-obligation bench — structured-judge baseline

Same 190 cases as OBLIGATION_BENCH (sufficient, wrong-metric easy,
wrong-metric hard). The judge is the structured `deepseek-chat`
admission prompt from JUDGE_OBLIGATIONS (support / period / scope /
metric; shown quotes, headers, locations; no gold).

| condition | n | judge inadmissible | parse errors | det. admissible L1+L2+L3 | det. admissible +L4 |
|---|---|---|---|---|---|
| sufficient | 65 | 3 | 0 | 65 | 56 |
| wrong_metric_easy | 65 | 65 | 0 | 65 | 3 |
| wrong_metric_hard | 60 | 56 | 0 | 60 | 60 |

`sufficient` should be admissible; the wrong-metric conditions
should be inadmissible. The judge sees exactly the evidence and the
question, so this is the strong model baseline for the L4 metric rule.

Note: the judge also sees the section/note location, so its scope
verdict is a model-based scope check, not a deterministic one.
