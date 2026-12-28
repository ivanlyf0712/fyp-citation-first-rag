# Comparison on the v2 bank (65 questions, explicit period)

Deterministic scoring; 95% bootstrap CI; McNemar vs the agent on the same items.

| system | correct | 95% CI | McNemar p vs agent |
|---|---|---|---|
| agent | 53/65 = 0.82 | [0.72, 0.91] |  |
| agent_nocheck | 55/65 = 0.85 | [0.75, 0.92] | 0.617 |
| chunk | 42/65 = 0.65 | [0.52, 0.75] | 0.037 |
| llamaindex | 38/65 = 0.58 | [0.46, 0.71] | 0.005 |
| llama_citation | 36/65 = 0.55 | [0.43, 0.68] | 0.002 |
| clip | 20/65 = 0.31 | [0.20, 0.43] | 0.000 |
