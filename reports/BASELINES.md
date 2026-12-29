# Baselines — how the citation-first pipeline compares

Same filings, same questions, same answer model (`deepseek-chat`), same scoring
(exact number with sign/scale tolerance). Bohai 2024 unless stated.

| system | concept (14) | paraphrase (19) | verification | source |
|---|---|---|---|---|
| **citation-first pipeline (ours)** | **12.7** | **12.7** | L1–L2, L3 in progress | [RESULTS.md](../RESULTS.md) |
| LlamaIndex 0.14.26 — CitationQueryEngine | 10 | 12 | inline `[n]`, none checked | [BASELINE_LLAMAINDEX_CITATION.md](BASELINE_LLAMAINDEX_CITATION.md) |
| LlamaIndex 0.14.26 — default RAG | 9 | 11 | none | [BASELINE_LLAMAINDEX.md](BASELINE_LLAMAINDEX.md) |
| chunk RAG (same retrieval budget) | 12 | 9 | none | [BASELINE_CHUNK.md](BASELINE_CHUNK.md) |
| agent, verification off | 10 | 10 | none | [BASELINE_NO_CHECK.md](BASELINE_NO_CHECK.md) |
| page-image CLIP (top-3 pages) | 3 | 4 | none | [BASELINE_PAGE.md](BASELINE_PAGE.md) |

## What the comparison says

- **A mainstream framework is the strongest comparison.** LlamaIndex's
  citation-aware engine (inline `[n]` citations, top-5, default splitter) reaches
  10/14 and 12/19 on Bohai — close to the citation-first pipeline. Citation-aware
  retrieval is not where the gap is.
- **The gap appears only when evidence is insufficient.** With every quote carrying
  the answer removed, chunk RAG gives 7 confident wrong answers; the citation-first
  pipeline gives 2 and refuses the rest ([RESTRICTION.md](RESTRICTION.md)).
- **With verification switched off on the agent itself**, the checks almost never
  fire on ordinary questions (0 unsupported numbers in 33), so the checks buy
  almost nothing on ordinary questions and everything on the insufficient case.
- **Chunk size matters**: LlamaIndex default splitting (1024/200) beats our earlier
  512/64 run (9→9 concept; 11→8 paraphrase vs 512/64: 8/8). We report the default.
- **Page images alone are far worse** (CLIP top-3: 3/14, 4/19) — but CLIP is a
  generic encoder, not a document retriever; ColPali would be stronger and could
  not be downloaded here.

## Caveats

- All baselines use the same answer prompt and scoring; the frameworks differ in
  chunking and retrieval, which is the point, but a tuned baseline could close
  some of the gap.
- LlamaIndex CitationQueryEngine answers occasionally included numbers in citations
  (`[1]`, `[2]`); those markers are stripped before scoring.
- The Bohai question sets are the author's own; the blind set is still missing.
