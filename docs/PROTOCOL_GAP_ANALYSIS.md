# Protocol vs the CAES9542 slide proposal — implementation audit

*2 January 2027. Source of the proposal: `/Users/ivanlee/Downloads/Artificial (1).pdf`,
the 39-slide CAES9542 presentation "Citation-first retrieval protocol for
financial documents" (Canva deck, 2026). The question answered here: did the
repository implement the solution those slides — and the papers cited in them —
described?*

Short answer: **no.** The repository implements the *current* supervisor topic
(citation verification / obligation admission, see
[SPEC.md](SPEC.md) and [NOVELTY_AUDIT.md](research/NOVELTY_AUDIT.md)), not the
earlier **multimodal retrieval + permissions + relational DB + GraphRAG**
pipeline proposed in those slides. Several components from the slides exist in
part; the combined pipeline, the OCR service, the page-image retriever,
permission-based retrieval and GraphRAG do not. Every claim below is matched to
a file, a report or a measurement.

## 1. The slide proposal and its papers

| slide | proposal | cited paper (verified 2 Jan 2027) | paper's actual proposal |
|---|---|---|---|
| 11–14 | text-only pipelines fail because models cannot read images, graphs, permissions, document relations | — | problem framing |
| 15–19 | fix the four failures and join them into one pipeline | Faysse et al., 2024 (ColPali, arXiv:2407.01449); Namboothiri, 2026 (TrustNLP 2026, pp. 256–271); Edge et al., 2024 (GraphRAG, arXiv:2404.16130) | ColPali: page-image retrieval with a vision-language model; Namboothiri: **Authorization-First Retrieval**, a pipeline-ordering solution enforcing least privilege; GraphRAG: entity/community graph + summaries for query-focused summarisation |
| 21–23 | "Unlimited OCR", whole document in one request, flat cost, OpenAI-compatible API | Baidu ERNIE Team, 2026, "Unlimited OCR Works 2", arXiv:2610.39308 | long-horizon OCR model (v2) |
| 24–25 | BGE-M3 embedding: multilingual (Chinese), multiple retrieval methods | Chen et al., 2024, BGE-M3, arXiv:2402.03216 | multi-lingual, multi-functionality, multi-granularity embeddings |
| 26–27 | DeepSeek V4 Flash as the answering LLM: bilingual, long context | DeepSeek, 2026 (V4 Flash API) | bilingual/long-context model |
| 28–31 | OCR/layout parsing on **200 reports**; four indexes (lexical, dense, graph, page-image); every answer **returns page and bounding box**; four-way fusion half-working | — | — |
| 32–34 | moving on: fusion + table-aware chunking; **permission filter on the retrieval path**; labelled question set + ablation | — | — |

## 2. What the repository actually has

| proposal | status | evidence |
|---|---|---|
| OCR (Unlimited OCR, whole-document, flat cost) | **not implemented**. Parsing is Docling + PyMuPDF layout/text extraction. Pages without a text layer are flagged `[page has no text layer: OCR required]` — the OCR path is not built. | `finrag/ingest.py`; corpus parsed with OCR off ([CORPUS.md](../reports/CORPUS.md)) |
| BGE-M3 embeddings | **not implemented**. Dense index is `bge-small-en-v1.5` (384-d), English; the code mentions BGE-M3 only as the drop-in if the corpus turns bilingual. | `finrag/vectors.py` (`MODEL_ID`) |
| DeepSeek V4 Flash as answerer | **not as stated**. Code default for answers is `deepseek-chat`; `deepseek-flash` is the default **vision** model. (`deepseek-v4-pro`, `deepseek-reasoner` are supported alternatives; a reasoner gain was measured and reverted.) | `finrag/llm.py` (`DEFAULT_MODEL`), `finrag/vision.py` |
| ColPali multimodal page retrieval + relational DB | **not implemented**. Text/table rows are units; retrieval is BM25 + bge-small, RRF, bge-reranker. Page-image retrieval is a **CLIP baseline** (16/65 pooled; 31/65 with tiled CLIP) — not ColPali, and it is used as a baseline, not in the answer path. There is no relational DB: storage is JSONL + `.npz`. | [PAGE_IMAGE_ARM_TILED.md](../reports/PAGE_IMAGE_ARM_TILED.md), [PAGE_PIXELS.md](../reports/PAGE_PIXELS.md); `finrag/vectors.py`; archived `docs/archive/VISUAL_SPEC.md` ("no relational database") |
| Permission-based / authorization-first retrieval (Namboothiri) | **not implemented**. No users, roles or access policy in the live code. The restriction experiment removes evidence from the corpus to simulate one permission case; the old permission-aware modules are archived in `finrag/legacy/`. | `scripts/restriction_eval.py`, [RESTRICTION.md](../reports/RESTRICTION.md); `finrag/legacy/` |
| GraphRAG | **not implemented as GraphRAG**. A typed graph of documents, statements, notes, tables, units and metrics is built (7,048 nodes / 14,701 edges for Bohai) and used for the L3 **scope check**; there are no community summaries, no query-focused global summarisation, no GraphRAG retrieval. | `finrag/kg.py`; [GRAPH.md](../reports/GRAPH.md) |
| four indexes — lexical, dense, graph, page-image | **partly**. Lexical (BM25) + dense (bge-small) are fused (RRF) and reranked. The graph is a verification instrument, not a retrieval arm. Page-image CLIP exists as an evaluation arm, not in fusion. There is no four-way fusion. | `finrag/tools.py` `search_expanded`, `score_agent.py`; no page-image/graph in the agent retrieval path |
| "OCR and layout parsing on 200 reports" | **not supported**. Corpus: **88 HKEX filings, 17,430 pages, 574,430 units** (plus 63 parsed FinanceBench documents, 306,526 units). No 200-report set exists. | [CORPUS.md](../reports/CORPUS.md), [EXTERNAL_DATA.md](EXTERNAL_DATA.md) |
| "every answer returns page and bounding box" | **party**. Units carry page + bbox; cited units are rendered as crops/boxes in the app; the JSON answer returns unit ids and the verifier failures, not bbox coordinates. | `finrag/ingest.py`, `app.py`, `finrag/tools.py` (`unit_view`) |
| "fusion + table-aware chunking" | **partly**. Tables are parsed to row units whose embeddings are prefixed with the header (table-aware); fusion is lexical + dense only. Table-context ranking was tested (negative result). | `finrag/vectors.py` `unit_contexts`; [TABLE_CONTEXT.md](../reports/TABLE_CONTEXT.md) |
| "permission filter on the retrieval path" (moving on) | **not done**, by design — permission-aware operation is archived as a superseded direction. | [DIRECTION.md](DIRECTION.md) |
| "labelled question set + ablation results" (moving on) | **done after the slides**: 65-question bank with audit, codebook and adjudication; frozen-bank runs 59–63/65; baselines; paired ladder; unseen-30. | [BANK_PROTOCOL.md](BANK_PROTOCOL.md), [FROZEN_RESULTS.md](../reports/FROZEN_RESULTS.md), [SUFFICIENCY_BENCH.md](../reports/SUFFICIENCY_BENCH.md) |

**Verdict.** The slides' "solution suggested by the papers" (combine OCR +
ColPali + authorization-first retrieval + GraphRAG, with BGE-M3 and DeepSeek V4
Flash) was **not implemented**. The project instead answers a different
question — what a citation establishes, and how an answer can be admitted only
when its cited evidence covers the question's obligations. The graph, page
images, page/bbox units and charts are reused as **instruments**, not as the
multimodal retrieval stack the slides proposed.

## 3. What the verified papers would change if they *were* the plan

- **Namboothiri (AFR)** is a pipeline-ordering result for multi-agent RAG. The
  current protocol has no users or permissions, so there is nothing to order.
  Implementing it is a project of its own, and it is outside the current topic.
- **ColPali** is a trained late-interaction page-image retriever. The repository
  has only a zero-shot CLIP baseline: it is a baseline, not the proposed
  multimodal retriever. A ColPali-style retriever is a future-work item, not a
  claim.
- **GraphRAG** answers global queries through community summaries. The project's
  graph is a scope index (statements/notes/units/metr​ics), a different use.
  Calling it GraphRAG would be wrong.
- **Unlimited OCR / BGE-M3 / DeepSeek V4 Flash** are plausible engineering
  substitutions, but none is in the code; do not list them as implemented.
- **CiteVQA** (not in the slides, but in the literature) already evaluates
  element-level bounding-box attribution across 711 PDFs. The project cannot
  claim bbox-level multimodal attribution as new.

## 4. Against the literature-scan programme (LITERATURE/POSITIONING)

The 26 Dec programme recommended S1 (obligation contract), paired evidence sets,
risk–coverage, model-verifier baselines, a geometry cell binder and a second
filing. Status on 2 Jan 2027:

| recommendation | status |
|---|---|
| typed obligation contract | **partial**: L1 support, L2 period, L3 scope are built and measured; L4 (metric/operands/metric-naming) is a prototype. There is no question→obligation parser. |
| paired perturbation benchmark | **partial**: 175 paired cases (sufficient/fabricated/wrong-year/wrong-scope) on one filing; plus a 125-case metric-obligation bench. No second filing, no double annotation, no blind labels. |
| risk–coverage / both directions | **partial**: acceptance per level per condition is reported; no risk–coverage curve; no per-question coverage measure. |
| geometry (Kaya-style) cell binding | **not done**: L2 maps header↔row cells from Docling rows. Kaya's public engine shows the Docling grid is weaker than printed-word geometry on FinTabNet (24/114 vs 80/114). A comparison or adoption is open. |
| model-verifier baselines | **partial**: one structured `deepseek-chat` judge on the 175 cases (168/175 agreement). No FinGround-style atomic verifier, no Sufficient-Context/RINSE prompt judge, no Kaya engine, no Jev comparison. |
| second filing | **partial**: BOC HK 10 questions at 0.60 on the older configuration; FinanceBench numeric subset 38: 7 admitted correct / 15 correct withheld / 8 wrong admitted / 8 wrong withheld. Not a frozen second-filing claim. |
| blind 30 with second annotator | **not collected** (protocol + template ready). |
| table-aware column headers, captions, scope | **done**: section, context, note_topic, statement_kind, table_caption; typed graph; 0/25 wrong-scope accepted. |
| `computation` requirement & operand citation | **done for sums**; L4 operand rule is largely redundant with L1 + `computation` (an uncited operand already fails L1). A missing-operand condition is not measured. |
| charts | **done as a side arm**: figure-label index + vision, 5/5 end-to-end on 5 questions; not a core claim. |
| multimodal retrieval | **not done**: CLIP baseline only; not ColPali. |

## 5. What to do about the mismatch

1. **Do not present the old deck.** Its "current progress" numbers (200 reports,
   four indexes, page+bbox, four-way fusion) are not what the repository has.
   The current deck is [presentation.html](presentation.html); the claim and
   evidence in [NOVELTY_AUDIT.md](research/NOVELTY_AUDIT.md) and
   [SPEC.md](SPEC.md) are the ones to defend.
2. If asked about the earlier plan: say the project *pivoted* after the
   CAES9542 progress report (30 Nov 2026) to the supervisor's current question —
   what a citation establishes — and that the pivot kept page/table units, the
   scope graph, the page-image baseline and the chart arm as instruments. Honest
   pivots are normal; claiming the old stack is not.
3. If the multimodal requirement must be met: the chart path
   (`search_figures → read_chart`, 5/5) and the tiled page-image baseline
   (31/65) are what exists; do not present them as a multimodal retriever.
4. Close the novelty gaps in [NOVELTY_AUDIT.md §5–6](research/NOVELTY_AUDIT.md)
   before the final report; the most urgent are the head-to-head against
   FinGround/Jev/Kaya and the blind second-annotator set.


## 6. If the old Canva deck is reused for the 11 Jan talk

The old deck cannot be presented as current progress. If it is reused, these
slides must be edited or removed; otherwise use [presentation.html](presentation.html).

| old slide(s) | problem | required fix |
|---|---|---|
| 1, 11–19 | frames the project as multimodal retrieval + permissions + graphs; not the current question | replace with "what a citation establishes" and the obligation contract; or use the new deck |
| 21–27 | tech stack: Unlimited OCR, BGE-M3, DeepSeek V4 Flash | remove from "built"; these are not in the repository. Current stack: Docling/PyMuPDF, bge-small, BM25+RRF+reranker, deepseek-chat, scope graph, chart tools |
| 29–31 | "200 reports"; four-index fusion; page+bbox | 88 HKEX filings + 63 FinanceBench docs; lexical+dense fused, graph for scope, page-image as a CLIP baseline; page/bbox in unit records and UI, not in the JSON answer |
| 32–34 | permission filter, fusion, table-aware chunking "moving on" | permission is archived; fusion is two-way; tables are row units with header context |
| 35–37 | "implement abstract theoretical solutions" | state the verified novelty (reporting scope + obligation admission) and the honest pivot; do not claim the multimodal/permission/GraphRAG stack |
| new | — | add one slide: what is new / what is prior art, from [NOVELTY_AUDIT.md](research/NOVELTY_AUDIT.md) and slide 9 of the new deck |

Answer if asked "did you implement the solution in the papers?":

> "No. The earlier CAES9542 plan proposed joining OCR, ColPali, permission-aware
> retrieval and GraphRAG. After the November progress report the project moved
> to the current topic — citation verification. We kept the page/table units,
> the statement/note graph (as a scope instrument), the page-image baseline and
> the chart path; we did not build the OCR service, ColPali, authorization-first
> retrieval or GraphRAG. The contribution is the obligation contract, not that
> stack."
