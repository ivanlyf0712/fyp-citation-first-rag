# Citation verification for multimodal financial QA

Ask a question about a 277-page annual report and get an answer in prose that
cites the page, the box and the exact quote it came from. If a number in the
answer cannot be found in a quote it cites, **the answer is withheld**.

![Page 18 with every numeric unit boxed; the net-profit row is highlighted](docs/images/page_boxes.png)

**What is new (audited 2 Jan 2027).** Financial citation verification is
re-cast as an **admission contract over the question's evidence obligations**:
the value, its year, and its **reporting scope**, checked deterministically
after the answer is written, with a paired profile of false admission per
obligation and refusal of sufficient evidence. The earlier deterministic cell
checks (Kaya 2026), typed obligations at retrieval (EON-RAG 2026), claim-level
financial verification (FinGround, ACL 2026) and sufficiency autoraters
(Sufficient Context, RINSE) are prior art; the reporting-scope obligation and
the two-sided admission profile are the gap this project fills. See
[docs/research/NOVELTY_AUDIT.md](docs/research/NOVELTY_AUDIT.md) and
[docs/PROTOCOL_GAP_ANALYSIS.md](docs/PROTOCOL_GAP_ANALYSIS.md).

**Multimodal scope.** The core is text and table rows (the assigned topic's
"multimodal" is covered by tables plus the chart arm and the page-image
baseline). The old CAES9542 plan — Unlimited OCR, ColPali, authorization-first
retrieval, GraphRAG — was **not** implemented; see
[docs/PROTOCOL_GAP_ANALYSIS.md](docs/PROTOCOL_GAP_ANALYSIS.md).

## Demo

**Command line, two minutes** (needs `DEEPSEEK_API_KEY`):

```bash
export DEEPSEEK_API_KEY=sk-...
./scripts/demo.sh
```

It prints the corpus size, answers one question with its citations, then asks the
same question with the evidence removed — and shows what the system does when the
quote cannot support the answer.

**In the browser**, the bench turns each page into clickable evidence.

1. **Upload** an annual report and parse a page range (about 5 s/page, cached).
2. **Click any box** on the page — the right panel shows that unit's crop, its
   quote and its numbers, with *Accept as evidence* / *Delete*.
3. **Ask** in the fourth tab. You get the answer, a verdict, the cited units as
   cropped images, and the tool calls the model made. If a number is not in the
   cited quotes, the panel turns amber and the answer is not shown.

The crop beside every citation is taken from the PDF at that unit's box:

![The Net profit row as returned with a citation](docs/images/crop_row.png)

**Slides:** [docs/presentation.html](docs/presentation.html) — 15 slides,
arrow keys to move, no server needed.

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate      # Python 3.11+
pip install -r requirements.txt

# 1. put a text-layer annual report in samples/ (they are not redistributed)
# 2. parse it into units — one page ≈ 5 s, cached per page
python scripts/build_unit_corpus.py --pdf samples/my_report.pdf \
    --out annotations/corpus/units.jsonl

# 3. open the bench
streamlit run app.py
```

Asking needs a DeepSeek API key, entered in the sidebar (session only). Parsing,
retrieval and the annotation bench run offline.

## How it works

```
PDF
 │
 ├─ Docling ─────► layout regions, table structures
 └─ PyMuPDF ─────► text layer, word boxes, page renders
        │
        ▼
     UNITS   (doc, page, bbox, quote, value)
        │      text = paragraphs, table = rows, figures = captions
        ▼
   RETRIEVAL   BM25 + bge-small embeddings → RRF fusion → cross-encoder rerank
        │      query expansion rewrites the question into report vocabulary
        ▼
     AGENT     a hand-written JSON tool loop (no framework)
        │      tools: search_expanded, search_bm25, search_semantic,
        │             find_row, read_table, read_unit
        ▼
  VERIFICATION every number in the answer must appear in a cited quote;
        │      a cited row must hold it in the asked-for year's column;
        │      Group questions may not be answered from notes or segments
        ▼
    ANSWER or REFUSAL (with the failed check, logged)
```

Each step exists because of a measured failure:

| step | why it is there |
|---|---|
| units, not chunks | a citation must be a page region you can crop and show |
| row-level table units | a whole-table citation cannot tell "net profit" from "operating income" |
| header and section on each unit | the same label appears on the primary statement and in the notes |
| expansion + rerank | paraphrases score 0.20 without them, 0.80 with |
| verification | without it, the model writes numbers no quote contains |

## What each part does

| module | role |
|---|---|
| `finrag/ingest.py` | PDF → units; Docling for structure, PyMuPDF for text boxes; per-page cache |
| `finrag/overlay.py` | draws unit boxes on a page render, highlights the selected one |
| `finrag/ui.py` | crops a unit's region, formats answers |
| `finrag/retrieve.py` | BM25 with CJK bigrams, RRF fusion |
| `finrag/vectors.py` | `bge-small-en-v1.5` index, saved as `.npz` + manifest |
| `finrag/sections.py` | attaches the nearest page heading to every unit |
| `finrag/tables.py` | groups rows into the table they came from |
| `finrag/agent_rag.py` | tools, the tool loop, and verification |
| `finrag/llm.py` | DeepSeek client and an offline stub |
| `finrag/annotations.py` | accepted evidence, questions, reset |
| `finrag/real_eval.py`, `metrics.py` | scoring, Wilson intervals, McNemar |
| `finrag/select.py` | select-then-extract experiment (measured, not used) |

| script | role |
|---|---|
| `scripts/build_unit_corpus.py` | parse a PDF to `units.jsonl` |
| `scripts/score_agent.py` | run a question set through the agent |
| `scripts/restriction_eval.py` | evidence withheld — the permission experiment |
| `scripts/enforcement_eval.py` | what verification catches, with it on and off |
| `scripts/retrieval_refine.py` | the four retrieval arms |
| `scripts/reproduce.sh` | rebuild every table in `RESULTS.md` |

## Corpus

**88 annual reports, 17,430 pages, 574,430 units** (115,754 table rows, 5,103
figure regions) — banks, property, REITs, utilities, retail, expressways,
shipping, telecoms, pharma and more, in English and Chinese. 80 HKEX filings
were added in bulk and parsed with OCR off; six image-heavy filings timed out
and are recorded as skipped. Every parsed page succeeded without failure
([CORPUS.md](reports/CORPUS.md)).

On this scale, a question without a company name retrieves another company's
row: value-R@5 falls from ~0.9 on one filing to 0.06 on five merged filings —
entity scope is the same failure as L3, one level up ([SCALE.md](reports/SCALE.md),
[ENTITY_SCOPE.md](reports/ENTITY_SCOPE.md)).

## Results

[RESULTS.md](RESULTS.md) is the single source of truth;
[reports/FROZEN_RESULTS.md](reports/FROZEN_RESULTS.md) has the per-run table.

**Main bank** (65 questions, frozen v6 bank): four frozen-protocol runs
**59–63/65** (mean 61.75; strict scoring, alternatives ignored: 59–63); eight runs
including post-refactor controls span **59–64**. Wrong, rejected (withheld) and
declined are reported separately.

**The verification ladder** (paired cases): L1 fabrication 0/65 admitted, L2
wrong-year 0/20, L3 wrong-scope 0/25; L4 (prototype) refuses 9/65 sufficient
answers — its incremental catch is not yet measured
([SUFFICIENCY_BENCH.md](reports/SUFFICIENCY_BENCH.md)).

**Baselines** (v2 bank, 65 questions): agent 53, agent with checks off 55, chunk
RAG 42, LlamaIndex default 38, LlamaIndex CitationQueryEngine 36, CLIP page-image
20; McNemar vs LlamaIndex p=0.005 ([COMPARE_V2.md](reports/COMPARE_V2.md)). The
LLM judge agrees with the deterministic scorer on 168/175 obligation cases
([JUDGE_OBLIGATIONS.md](reports/JUDGE_OBLIGATIONS.md)).

**Multimodal:** chart questions via `search_figures` + `read_chart` 5/5 with
automatic localisation (4/5 top-1; [CHART_AGENT.md](reports/CHART_AGENT.md));
page-image arm 16/65 with pooled CLIP, 31/65 tiled
([PAGE_IMAGE_ARM_TILED.md](reports/PAGE_IMAGE_ARM_TILED.md)).

**Outside the bank:** FinanceBench numeric-gold subset (38 items): 7 admitted
correct, 15 correct withheld, 8 wrong admitted, 8 wrong withheld
([FINANCEBENCH.md](reports/FINANCEBENCH.md)). Automated unseen-30: 22/30
([UNSEEN30.md](reports/UNSEEN30.md)) — the human blind-30 is still pending; a
filled sheet is validated by `scripts/validate_blind_set.py`.

## The finding

Verification proves a number exists in a quote. It cannot prove the quote answers
the question:

| | enforcement off | enforcement on |
|---|---|---|
| invented a number in no quote | 4 | **0 shown** |
| real number from the wrong row, year or entity | 4 | **4 still shown** |

[ENFORCEMENT.md](reports/ENFORCEMENT.md), [RESTRICTION.md](reports/RESTRICTION.md).

## Limitations

- **One English document.** A second (Chinese) filing parses into 10,052 units and
  retrieves at 0.73 once its header context is indexed and `bge-m3` is used, but
  the agent answers only 7 of 15 ([TENCENT.md](reports/TENCENT.md)).
- **Two English filings** (Bohai, BOC HK) and one Chinese; the second is small
  (10 questions, machine-mapped) and lands at 0.60.
- **60 questions, written by the author.** Three of the ten paraphrases are
  ambiguous; [AUDIT.md](reports/AUDIT.md) lists them and reports both scores.
- **Charts are read on demand.** `search_figures` finds the figure from the
  labels printed inside it and `read_chart` reads the crop with the vision model:
  5/5 end-to-end on the five BOC board-composition chart questions
  ([CHART_AGENT.md](reports/CHART_AGENT.md)). Label search uses the PDF text layer, not
  OCR; image-only charts still have a weak pixel localiser
  ([FIGURE_PIXELS.md](reports/FIGURE_PIXELS.md)). "Multimodal" here means tables plus
  charts, not a general image model.
- **Permissions are simulated** by removing evidence, not enforced by an access
  model.
- **The graph is a linker, not a reasoner.** Promoting twins into retrieval made
  answers worse (11/9 vs 12.7), so it is used for lookup and multi-hop only.
- **Negative results are documented** rather than hidden: table-level context
  (0.54), select-then-extract (0.16–0.36), label-similarity checks (unusable),
  graph promotion (worse) —
  see [TABLE_CONTEXT.md](reports/TABLE_CONTEXT.md), [SELECT_EXTRACT.md](reports/SELECT_EXTRACT.md).

## Presentation

Slides for the 11 Jan interim: [docs/presentation.html](docs/presentation.html)
(15 min), with [speaker notes](docs/PRESENTATION_NOTES.md) and
[anticipated Q&A](docs/PRESENTATION_QA.md).

## Reproduce

```bash
export DEEPSEEK_API_KEY=...
bash scripts/reproduce.sh        # corpus, 3 runs per set, restriction, tests
```

## Tests

```bash
python -m pytest -q              # 75 passed, no network
```

## Layout

```
app.py            annotation bench and Ask tab
finrag/           ingest, retrieval, vectors, agent, verification, vision,
                  scoring, graph, obligations
finrag/legacy/    archived synthetic-corpus / permission-aware modules
scripts/          corpus build, evaluations, baselines, experiments
tests/            75 tests
docs/             current specs and protocols (SPEC.md, DIRECTION.md, ...)
docs/archive/     superseded specs
docs/research/    literature, positioning, baseline scout
reports/          every result/evidence document (index: reports/README.md)
RESULTS.md        the single source of truth (history in it)
reports/FROZEN_RESULTS.md  frozen-bank four-run results
annotations/      question sets and accepted units (generated data gitignored)
```

Uploaded filings and generated corpora (`samples/`, `annotations/corpus/`,
`annotations/vectors/`) are gitignored where they can be regenerated; the
FinanceBench source PDFs were downloaded (63 of 84) and are in
`samples/financebench/`.
