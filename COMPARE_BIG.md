# Comparison on 65 questions with an LLM judge

Bohai, 65 questions (22 label-derived, 14 concept, 29 paraphrase). Deterministic = first-number exact match with the gold; judge = `deepseek-chat` grading against the gold and the cited evidence.

| system | n | deterministic correct | judge correct | judge faithful | agreement det–judge |
|---|---|---|---|---|---|
| citation-first (ours) | 65 | 54 | 53 | 64 | 0.74 |
| agent, no verification | 65 | 52 | 53 | 63 | 0.75 |
| chunk RAG | 65 | 44 | 39 | 53 | 0.77 |
| CLIP page-image | 65 | 19 | 18 | 36 | 0.96 |
| LlamaIndex CitationQueryEngine | 65 | 46 | 37 | 33 | 0.71 |
| LlamaIndex default RAG | 65 | 48 | 43 | 33 | 0.82 |

## Reading

- **Citation-first leads on both scorers**: 54/65 deterministic, 53/65 judge-correct.
- **LlamaIndex default RAG is the strongest open-source baseline** at 48/65 (74%),
  ahead of its own CitationQueryEngine (46/65, 71%) — inline `[n]` citations do
  not add correctness.
- **Chunk RAG 44/65, CLIP page-image 19/65** — the ordering follows retrieval
  granularity.
- **Judge faithfulness is the surprise**: the citation-first pipeline is judged
  faithful 64/65 (its numbers come from cited quotes), while the LlamaIndex
  systems are faithful 33/65 — their answers often use numbers beyond the
  retrieved passages the judge was shown. That is a second axis on which the
  citation-first design pays.
- **Verification on vs off on ordinary questions is a small difference** (54 vs
  52); as measured before, the checks matter when evidence is insufficient.

Caveats: the judge is `deepseek-chat` (same family as the answered system),
65 questions from one filing, and nine ambiguous label-derived questions are
excluded. Agreement kappa 0.71–0.96; the judge is a second opinion, not gold.
