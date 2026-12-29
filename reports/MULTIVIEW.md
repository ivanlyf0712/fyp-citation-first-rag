# Multi-view union ablation (29 paraphrase questions)

Question + three report-style rewordings, plus optionally a HyDE sentence or a
line-item label; union → rerank → agent.

| expansion | correct | wrong | rejected | declined |
|---|---|---|---|---|
| **three rewordings only** | **19/29** | 3 | 3 | 4 |
| + line-item label | 16/29 | 6 | 5 | 2 |
| + HyDE sentence | 15/29 | 7 | 5 | 2 |
| + both (earlier run) | 17/29 | 4 | 9 | 5 |

Adding views **lowers** accuracy. The default expansion was reverted to the
three rewordings; the multi-view branch is recorded as a negative result.
