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

## LLM judge on the same v2 answers

| system | judge correct | judge faithful | agreement with deterministic |
|---|---|---|---|
| agent, verification off | 55 | 64 | 0.88 |
| citation-first (ours) | 53 | **65** | 1.00 |
| chunk RAG | 42 | 52 | 0.93 |
| CLIP page-image | 19 | 41 | 0.96 |
| LlamaIndex CitationQueryEngine | 33 | 31 | 0.91 |
| LlamaIndex default RAG | 36 | 32 | 0.94 |

The judge agrees with deterministic scoring on the answer-correctness column; the
faithfulness column separates the citation-first pipeline (65/65) from the
LlamaIndex systems (31–32/65) — their answers use numbers beyond the evidence
shown. Full table: [COMPARE_JUDGE_V2.md](COMPARE_JUDGE_V2.md).
