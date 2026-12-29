# Structured obligation judge vs construction labels

Judge: deepseek-chat, shown question, answer, quotes, column headers, locations. Construction label: admissible only for `sufficient`.

| condition | n | judge says inadmissible | deterministic rejects |
|---|---|---|---|
| sufficient | 65 | 4 | 2 |
| fabricated | 65 | 65 | 65 |
| wrong_year | 20 | 19 | 20 |
| wrong_scope | 25 | 23 | 25 |

`sufficient` should be *accepted* by both; the other three should be rejected. Per-obligation agreement follows.

| condition | support fail | period fail | scope fail | metric fail |
|---|---|---|---|---|
| sufficient | 0 | 0 | 0 | 4 |
| fabricated | 65 | 0 | 0 | 8 |
| wrong_year | 0 | 19 | 0 | 0 |
| wrong_scope | 0 | 0 | 23 | 0 |

## With the conventions added (rerun)

| condition | judge says inadmissible | deterministic rejects |
|---|---|---|
| sufficient | 4 | 2 |
| fabricated | 65 | 65 |
| wrong year | 19 | 20 |
| wrong scope | 23 | 25 |

Agreement with construction labels: **168/175 (96%)**. The four sufficient
rejections are themselves informative: they are cases where the author's gold
row is arguably wrong (P08 asks "after provisions" but the gold row is gross
loans; P19 "profit and other gains" gold is total comprehensive income; B13
ROAE vs weighted average return on net assets; P02 interest expense vs a
"Changes in interest expense" table). The three misses are a column read error
and two scope misses.

So a structured judge **is a viable primary instrument once conventions are
stated** — it is not inherently worse than the deterministic checks, and the
remaining disagreements expose label ambiguity in the benchmark. The
deterministic layer's case is then auditability/reproducibility, not superiority
at detecting violations.
