# Statistical view of the 65-question comparison

Deterministic correctness; 95% bootstrap CI (5,000 resamples).

| system | overall | 95% CI |
|---|---|---|
| agent | 54/65 = 0.83 | [0.74, 0.92] |
| agent_nocheck | 52/65 = 0.80 | [0.69, 0.89] |
| chunk | 44/65 = 0.68 | [0.57, 0.78] |
| llamaindex | 48/65 = 0.74 | [0.63, 0.85] |
| llama_citation | 46/65 = 0.71 | [0.60, 0.82] |
| clip | 19/65 = 0.29 | [0.18, 0.40] |

Per-set accuracy (agent):

| set | n | correct |
|---|---|---|
| L | 22 | 21/22 |
| C | 14 | 12/14 |
| PA | 19 | 14/19 |
| PB | 10 | 7/10 |

McNemar, agent vs baseline (paired on the same 65 items):

| baseline | agent only | baseline only | p |
|---|---|---|---|
| agent_nocheck | 3 | 1 | 0.617 |
| chunk | 16 | 6 | 0.055 |
| llamaindex | 15 | 9 | 0.307 |
| llama_citation | 16 | 8 | 0.153 |
| clip | 37 | 2 | 0.000 |
