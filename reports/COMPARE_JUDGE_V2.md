# Comparison on 65 questions with an LLM judge

Bohai, 65 questions (22 label-derived, 14 concept, 29 paraphrase). Deterministic = first-number exact match with the gold; judge = `deepseek-chat` grading against the gold and the cited evidence.

| system | n | deterministic correct | judge correct | judge faithful | agreement det–judge |
|---|---|---|---|---|---|
| agent, no verification | 65 | 55 | 55 | 64 | 0.88 |
| citation-first (ours) | 65 | 53 | 53 | 65 | 1.00 |
| chunk RAG | 65 | 42 | 42 | 52 | 0.93 |
| CLIP page-image | 65 | 20 | 19 | 41 | 0.96 |
| LlamaIndex CitationQueryEngine | 65 | 36 | 33 | 31 | 0.91 |
| LlamaIndex default RAG | 65 | 38 | 36 | 32 | 0.94 |
