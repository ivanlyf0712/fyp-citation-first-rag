# Baseline scout — runnable open-source baselines for financial-document QA

**Date:** 2026-12-26  
**Scope:** three PDFs in [`samples/`](/Users/ivanlee/Documents/FYP/6-Code/samples): Bohai Bank 2024, BOC HK 2024, Tencent 2025.  
**Status:** scouting only for this agent. I installed nothing and changed no project code.

**A parallel job changed the tree during the scan; see "Current state" below.** Dependency resolutions below are `uv pip install --dry-run` results from before that job.

## Recommendation

**Use LlamaIndex 0.14.26 as the external baseline, in its plain RAG configuration**:
one `VectorStoreIndex` per PDF, LlamaIndex's default `SentenceSplitter`, top-5 dense
retrieval, `deepseek-chat` at temperature 0, local `bge-small-en-v1.5` for English and
`bge-m3` for Chinese, no reranker, no query expansion, and **no answer verification**.
Read each PDF page with the existing PyMuPDF text layer and record page metadata.
The LLM, embedder and top-5 budget are deliberately fixed to match the existing
comparison; chunking, retrieval and the synthesis prompt are LlamaIndex defaults.
An initial LlamaIndex implementation now exists in the tree (see Current state);
keep it and extend it rather than rebuilding from scratch.

This is deliberately the standard, untuned "naïve RAG" point. It is not expected to
beat the citation-first pipeline; it provides the recognised external implementation
that the project's hand-written [`BASELINE_CHUNK.md`](/Users/ivanlee/Documents/FYP/6-Code/BASELINE_CHUNK.md)
does not. That file already supplies the matched-retrieval-budget comparator
(700-character chunks, BM25 + dense + RRF, reranker, top-5). The new baseline answers
the separate question: *what does a mainstream framework's out-of-the-box RAG do on
these filings?*

LlamaIndex also has a built-in `CitationQueryEngine`; it can be enabled with one flag
as a stronger **citation-aware arm**. It still has no numeric verification or
withholding, so the pair isolates the contribution of citation-aware retrieval and
then the contribution of verification.

**Fallback:** Haystack 3.6.0. It is equally credible, adds only 11 packages to the
existing environment (vs 38 for LlamaIndex), has a built-in PDF converter and a clean
component pipeline, but no built-in citation query engine. Use it if the LlamaIndex
environment or APIs cause trouble in the first hour.

**Not selected for the 2–4 hour slot:** RAGFlow (Docker / macOS / 50 GB disk),
Microsoft GraphRAG (maintenance mode, Python <3.14, costly indexing),
FinQA/TAT-QA (oracle table-plus-text task, not end-to-end document QA), and the
2026 PageIndex project (promising, but Alpha and an unverified DeepSeek route).

## Current state at the end of the scan

While this report was being written, a **parallel job** installed LlamaIndex and
created a baseline in the working tree. This agent installed nothing and did not edit
those files.

- New: [`scripts/baseline_llamaindex.py`](/Users/ivanlee/Documents/FYP/6-Code/scripts/baseline_llamaindex.py)
  (00:45) and [`BASELINE_LLAMAINDEX.md`](/Users/ivanlee/Documents/FYP/6-Code/BASELINE_LLAMAINDEX.md)
  (00:46).
- Installed by the parallel job (observed at 00:47): `llama-index-core 0.14.26`,
  `llama-index-embeddings-huggingface 0.9.0`, `llama-index-llms-openai 0.9.1` and
  `openai 3.76.1`. `llama-index-llms-deepseek` is still absent; pandas remains
  3.1.1.
- Recorded Bohai results: **8/14 concept, 8/19 paraphrase**, with one declined in
  each set.
- Configuration: 277 page documents, `SentenceSplitter(512, 64)`, bge-small,
  top-5, **the same short prompt and direct DeepSeek HTTP call as the chunk
  baseline**.
- It does not yet cover BOC HK, Tencent, the evidence-removed probe, unsupported
  numbers, or the optional citation engine.
- `finrag/agent_rag.py` was edited at 00:46:40, after `BASELINE_LLAMAINDEX.md` was
  written; rerun before quoting the baseline numbers.

The 8/14 versus the chunk baseline's 12/14 should not be read as LlamaIndex being a
worse system: the parallel run has no BM25, no reranker, a different chunk size, and
the same short answer prompt as the chunk baseline. It is an external naive-RAG
reference, not a matched-budget contest.

Two labels matter. The existing implementation is **not** unmodified default
chunking (512/64 versus LlamaIndex's default 1024/200), and it uses LlamaIndex for
indexing/retrieval but not its response synthesizer. It is better described as
"LlamaIndex retrieval with the shared chunk-baseline prompt", not "LlamaIndex
default RAG". If the thesis needs the latter label, rerun with the library defaults;
if it needs a controlled external retrieval baseline, the current configuration is
defensible and should be described precisely.

## Environment evidence

| Check | Result |
|---|---|
| Hardware | Apple M4, 16 GB RAM, 52 GiB free at scan |
| Project Python | `.venv314` = Python 3.14.4; has torch 2.15.0, sentence-transformers 6.2.0, transformers 5.22.2, pymupdf 2.1, pypdf 6.21.4, pandas 3.1.1. At scan start it lacked `openai`, LlamaIndex and Haystack; the parallel job then installed LlamaIndex core/embeddings and `openai`. Haystack and `llama-index-llms-deepseek` remain absent. |
| Cached models | `BAAI/bge-small-en-v1.5` (133 MB weights), `BAAI/bge-m3` (4.3 GB cache), `BAAI/bge-reranker-base` (1.1 GB cache) |
| Offline check | bge-small loaded with `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` and `local_files_only=True`; 384-d vector produced. No new model download needed. |
| Docker | CLI exists at `/usr/local/bin/docker`, but the daemon is not running |
| Existing baselines | custom chunk RAG, verification-off agent, CLIP page retrieval, and now the parallel LlamaIndex retrieval baseline ([`BASELINE_CHUNK.md`](/Users/ivanlee/Documents/FYP/6-Code/BASELINE_CHUNK.md), [`BASELINE_NO_CHECK.md`](/Users/ivanlee/Documents/FYP/6-Code/BASELINE_NO_CHECK.md), [`BASELINE_PAGE.md`](/Users/ivanlee/Documents/FYP/6-Code/BASELINE_PAGE.md), [`BASELINE_LLAMAINDEX.md`](/Users/ivanlee/Documents/FYP/6-Code/BASELINE_LLAMAINDEX.md)) |
| PDFs | Bohai 277 pp / 754,562 chars; BOC HK 313 pp / 699,781 chars; Tencent 282 pp / 193,138 chars — 872 pages, ~1.65 M chars |

The HF cache path matters: LlamaIndex's `HuggingFaceEmbedding` defaults its
`cache_folder` to LlamaIndex's own cache directory, not `~/.cache/huggingface/hub`.
Pass the latter explicitly. This was tested directly with SentenceTransformers and
the existing bge-small snapshot; bge-m3 and the reranker are in the same cache. The
current LlamaIndex PDF reader is also PyMuPDF-based and emits one document per
page, so our page loader is consistent with that behaviour without installing the
reader package.

## Candidate shortlist

Star counts were retrieved from the GitHub REST API on 26 Dec 2026; they are a
popularity signal, not a quality proof. Install/effort is for this machine with the
existing venv and no new model weights.

| Candidate | What it is / evidence | Install path | What it would produce on our 3 PDFs | 2–4 h? | Offline likelihood |
|---|---|---|---|---|---|
| **LlamaIndex 0.14.26** | Open-source Python data/RAG framework; **53,383★**, MIT, active ([repo](https://github.com/run-llama/llama_index), [PyPI](https://pypi.org/project/llama-index-core/)). Has native DeepSeek and Hugging Face integrations, and a built-in `CitationQueryEngine`. | `pip` core + two integrations; dry-run adds 38 small packages, removes nothing. A parallel job has since installed core + embeddings and produced the first run. | One top-5 index per PDF; the existing Bohai run records 8/14 concept and 8/19 paraphrase (512/64 split, shared prompt); optional inline `[n]` citations; no verification. BOC HK/Tencent still to run. | **Yes, already implemented once** | **High** — cached embedders, no Docker, only DeepSeek API at runtime |
| **Haystack 3.6.0** | Deepset's modular RAG/orchestration framework; **27,328★**, Apache-2.0, active ([repo](https://github.com/deepset-ai/haystack), [PyPI](https://pypi.org/project/haystack-ai/)). | `pip` `haystack-ai` + `sentence-transformers-haystack`; dry-run adds 11 packages, removes nothing. | Explicit component pipeline (PDF → chunk → embed → retrieve → generate); page metadata and answers; no built-in citation engine, no verification. | **Yes, ~2–3 h** | **High** |
| **PageIndex 0.8.13** | Recent vectorless, reasoning-based RAG by VectifyAI; **41,428★**, MIT, active ([repo](https://github.com/VectifyAI/PageIndex)). Builds a hierarchical tree and has an LLM search it. Local mode supports text PDFs with page-level citations. | `pip install pageindex` (pypdfium2, LiteLLM, openai-agents, MCP, etc.); no local embedding model needed. | Per-document tree index + page search answers with page citations. Closer in spirit to citation-first retrieval, but not a numeric-checked system. | Borderline, 3–6 h | Medium–high; LLM calls for tree summary/search; DeepSeek via LiteLLM needs a probe |

### Screened out

- **RAGFlow 1.1.0** — the strongest document-specific option in principle. **95,885★**,
  Apache-2.0, active; DeepDoc layout/OCR/table handling and a citation UI. But it
  requires Docker (≥24, Compose ≥2.26), 4 CPU cores, 16 GB RAM and 50 GB free disk;
  its platform-support documentation notes macOS is not currently supported, and the
  Docker daemon here is off. 52 GiB free is borderline for images and data. Effort
  is more than half a day, offline probability low. It would produce the best
  structure-aware extraction of the three PDFs, but it cannot be the 2–4 hour
  baseline.
- **Microsoft GraphRAG 3.3.0** — **37,221★**, MIT; the paper
  ["From Local to Global"](https://arxiv.org/abs/2404.16130) describes the entity
  graph/community-summary method. The current README says the project is largely in
  maintenance mode and warns indexing is expensive. PyPI 3.3.0 requires Python
  <3.14, so it needs a separate 3.12 environment. It also needs an embedding
  provider; this environment's DeepSeek-compatible endpoint is used for chat, not
  embeddings, so local embeddings would have to be wired in. Extracting entities and
  community summaries from ~1.65 M characters is not a safe 4-hour job, and global
  summary answers do not target
  single table-cell numbers. **LightRAG 1.5.8** (**41,325★**, EMNLP 2025,
  [arXiv](https://arxiv.org/abs/2410.05779)) is the same class of cost/benefit
  problem. GraphRAG/LightRAG are later-work comparisons; RAGFlow is the heavier
  document-engine alternative, for a Docker-capable machine.
- **FinQA (EMNLP 2021) / TAT-QA (ACL 2021)** — **420★** / **150★**, MIT. These are
  strong *dataset* contributions but not runnable whole-PDF systems. FinQA's
  examples contain a question plus a gold table and pre/post paragraph text; TAT-QA
  is explicitly a hybrid tabular-and-textual benchmark. Their pipelines train or
  run BERT/RoBERTa-style retrievers and program/tag generators, and TAT-QA's TagOp
  setup wants Python 3.7, `torch-scatter`, and downloadable checkpoints. They would
  produce a numeric answer/program only after the table and evidence are supplied;
  that makes them an *oracle-evidence upper bound*, not a comparison for PDF →
  retrieval → answer. Not a 2–4 hour baseline.
- **RAG-Challenge-2** — **2,483★**, MIT; won both nominations of the Enterprise RAG
  Challenge 2 using Docling parsing, parent-document retrieval, LLM reranking and
  structured outputs. Very relevant to annual reports, but it is competition code,
  needs OpenAI/Gemini keys, and says a GPU helps. Adapting it to DeepSeek-only and
  this machine is not a 2–4 hour job.
- **LangChain** — **151,178★**, MIT, active. It is credible, but has no single
  canonical "default RAG": one must choose and wire a vector store, embedder and
  retriever. It would produce another chunk-RAG baseline with no advantage over
  LlamaIndex for this comparison. It is not shortlisted.
- Also not shortlisted: **FinRobot** (**8,647★**) is a broad financial-agent platform
  rather than a document-QA baseline. **FinRAGBench-V** (EMNLP 2025) and
  **FinMRAGBench** (ACL 2026) are benchmarks, not baselines; they are future
  evaluation resources, not something to run on our three PDFs.

## Why LlamaIndex is the one to build

1. **Recognition and fit.** It is one of the most widely used pip-installable RAG
   frameworks in this category, MIT-licensed, with a native DeepSeek LLM package and
   a local Hugging Face embedding package. Source nodes carry page metadata, and it
   has a built-in citation query engine, both of which map cleanly onto this project's
   comparison.
2. **It is actually installable here.** A dry run of
   `llama-index-core==0.14.26`, `llama-index-llms-deepseek==0.5.0` and
   `llama-index-embeddings-huggingface==0.9.0` resolves 93 packages and would install
   38, **with no uninstall or downgrade**. PyPI metadata says Python
   `>=3.11,<4.0`, so 3.14.4 is accepted.
3. **No new model downloads.** The only models are the already-cached bge-small,
   bge-m3 and optional bge-reranker. Torch/sentence-transformers are already in the
   project venv. Runtime is offline except for DeepSeek chat calls.
4. **No Docker and no large download.** It is pip-only.

**Caveat:** the current LlamaIndex README says the company's primary focus has moved
to LlamaParse/LiteParse, while the OSS framework remains available and active. For a
thesis baseline this is a project-direction caveat, not a functional blocker.

**Do not install `llama-index-readers-file`.** Version 0.8.0 pins `pandas<3`; a dry
run shows it would uninstall the existing pandas 3.1.1 and install 2.3.3. This is
unnecessary: the script below uses the existing PyMuPDF text layer, which is also
what the current LlamaIndex PDF reader implementation uses. Install only the three
packages above (and do not install the `llama-index` starter bundle, which includes
the reader package).

## Recommended baseline — exact plan

The core retrieval half of this plan has effectively been run in parallel: see
[`BASELINE_LLAMAINDEX.md`](/Users/ivanlee/Documents/FYP/6-Code/BASELINE_LLAMAINDEX.md).
That implementation uses LlamaIndex indexing/retrieval plus the shared short prompt,
not the native LLM or citation engine. The material below is the from-scratch
full-framework configuration and the extension path for the parts still missing
(other filings, removal probe, citations). Do not overwrite the existing script
without checking with the lead.

### Controlled configuration

- **Corpus:** index each PDF separately; do not mix documents in one index.
- **Text extraction:** PyMuPDF page text, one `Document` per page, metadata
  `{"doc", "page"}`. This holds ingestion constant with the existing chunk baseline
  and avoids the reader dependency.
- **Chunking:** LlamaIndex default `SentenceSplitter` (1,024 tokens, 200 overlap).
  With one page per document, most pages become one chunk; this is the deliberately
  untuned page-level "naïve RAG" point. The existing matched-chunk baseline is
  [`BASELINE_CHUNK.md`](/Users/ivanlee/Documents/FYP/6-Code/BASELINE_CHUNK.md).
- **Retrieval:** default dense retriever, `similarity_top_k=5`. No BM25, no reranker,
  no query expansion. (The existing pipeline uses all three; the existing chunk
  baseline includes BM25/RRF/reranker.)
- **LLM:** `deepseek-chat`, temperature 0, max_tokens 700, using the existing
  `DEEPSEEK_API_KEY` / `DEEPSEEK_BASE_URL`.
- **Embeddings:** `BAAI/bge-small-en-v1.5` for Bohai and BOC HK;
  `BAAI/bge-m3` for Tencent. Run the Tencent pass separately so bge-m3 is the only
  big model in memory.
- **No verification.** The model's answer is shown as-is. Record numbers in the
  answer that do not occur in any retrieved source node; that is the baseline's
  unsupported-number rate.
- **Optional citation arm:** enable `CitationQueryEngine`; strip `[n]` markers before
  numeric scoring. It cites sources but still does not check them.
- **Do not change the prompt to the citation-first agent's tool prompt.** The
  framework's default synthesis prompt is part of the default-RAG baseline.

### Scope

Use the existing question files. They all contain `question`, `gold_value`, `qid`,
`doc`; the answer scorer already exists in the project.

| Priority | File(s) | PDF | Questions |
|---|---|---|---:|
| Direct comparison with `BASELINE_CHUNK.md` | `annotations/questions_blind.jsonl`, `annotations/questions_paraphrase2.jsonl` | Bohai | 14 + 19 |
| All three PDFs | `annotations/questions_bochk.jsonl` | BOC HK | 10 |
| All three PDFs | `annotations/questions_tencent.jsonl`; use `bge-m3` | Tencent | 15 |
| If time permits | `annotations/questions.jsonl`, `annotations/questions_paraphrase3.jsonl`, `annotations/questions_hard.jsonl` | Bohai | 31 + 10 + 10 |
| Decisive check | `annotations/questions_blind.jsonl` with `--restrict` | Bohai | 14 |

That is 58 questions for the core all-PDF pass, 109 text-only questions if the Bohai
sets are added, plus the 14-question evidence-removed probe. The chart set needs a
vision model; the multi-hop ratios are designed around the project's graph/code
path. Exclude both from this text-only baseline.

### Install and environment

Run only when no other job is installing into `.venv314`.
At the time of writing, `llama-index-core` and `llama-index-embeddings-huggingface`
are already installed; the command below will only add what is missing (including
the optional DeepSeek integration used by the reference sketch). Verify with a dry
run first.

```bash
cd /Users/ivanlee/Documents/FYP/6-Code
set -a; source "$HOME/Desktop/corpchat-rag/.env"; set +a
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export TOKENIZERS_PARALLELISM=false

.venv314/bin/python -m pip freeze > /tmp/fyp_env_before_baseline.txt

# Evidence check first; it must show no uninstall.
uv pip install --dry-run --python .venv314/bin/python \
  'llama-index-core==0.14.26' \
  'llama-index-llms-deepseek==0.5.0' \
  'llama-index-embeddings-huggingface==0.9.0'

uv pip install --python .venv314/bin/python \
  'llama-index-core==0.14.26' \
  'llama-index-llms-deepseek==0.5.0' \
  'llama-index-embeddings-huggingface==0.9.0'
```

If the sandbox complains about uv's cache, prefix with
`UV_CACHE_DIR=/tmp/uv-cache`. Do not use `--no-deps`. After installation run
`.venv314/bin/python -m pytest -q` (the README records 60 passing tests); if
unexpected packages changed, restore from `/tmp/fyp_env_before_baseline.txt`.

LlamaIndex's own cache default is not the Hugging Face cache, so the script passes
`cache_folder=~/.cache/huggingface/hub` and `local_files_only=True`. The 3.14.4
environment and all three integrations resolved successfully in the dry run.

### Code sketch

The existing [`scripts/baseline_llamaindex.py`](/Users/ivanlee/Documents/FYP/6-Code/scripts/baseline_llamaindex.py)
uses LlamaIndex for indexing/retrieval and a direct DeepSeek HTTP call for
generation. The sketch below is a **reference full-framework variant** that adds the
native DeepSeek LLM, `CitationQueryEngine` and the removal probe. Prefer extending
the existing script unless the lead wants this variant.

```python
#!/usr/bin/env python3
"""LlamaIndex naive-RAG baseline for the financial-document QA project."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

import pymupdf
from llama_index.core import Document, Settings, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.query_engine import CitationQueryEngine
from llama_index.core.response_synthesizers import get_response_synthesizer
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.deepseek import DeepSeek

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from finrag.agent_rag import answer_numbers, value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402

CITE = re.compile(r"\[\d+\]")
HF_CACHE = Path.home() / ".cache" / "huggingface" / "hub"


def page_documents(pdf: Path):
    with pymupdf.open(pdf) as doc:
        for page_no, page in enumerate(doc, start=1):
            text = (page.get_text() or "").strip()
            if text:
                yield Document(text=text, metadata={"doc": pdf.name, "page": page_no})


def contains_gold(text: str, gold: float) -> bool:
    flat = text.replace(",", "")
    return (f"{gold:,.0f}".replace(",", "") in flat
            or f"{abs(gold):g}" in flat)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--questions", nargs="+", required=True)
    ap.add_argument("--embed-model", default="BAAI/bge-small-en-v1.5")
    ap.add_argument("--out", required=True)
    ap.add_argument("--top-k", type=int, default=5)
    ap.add_argument("--citation-engine", action="store_true")
    ap.add_argument("--restrict", action="store_true",
                    help="remove chunks containing the gold value; Bohai concept probe")
    args = ap.parse_args()

    Settings.llm = DeepSeek(
        model="deepseek-chat",
        api_key=os.environ["DEEPSEEK_API_KEY"],
        api_base=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        temperature=0.0,
        max_tokens=700,
    )
    Settings.embed_model = HuggingFaceEmbedding(
        model_name=args.embed_model,
        cache_folder=str(HF_CACHE),
        local_files_only=True,
    )

    docs = list(page_documents(Path(args.pdf)))
    nodes = SentenceSplitter().get_nodes_from_documents(docs, show_progress=True)
    index = VectorStoreIndex(nodes)
    engine = (
        CitationQueryEngine.from_args(index, similarity_top_k=args.top_k, llm=Settings.llm)
        if args.citation_engine and not args.restrict
        else index.as_query_engine(similarity_top_k=args.top_k)
    )

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as out:
        for qfile in args.questions:
            for q in load_jsonl(Path(qfile)):
                if q.get("gold_value") is None:
                    continue

                if args.restrict:
                    # A diagnostic, not the normal budget: get more candidates,
                    # drop every chunk containing the answer, keep top-k.
                    retriever = index.as_retriever(similarity_top_k=40)
                    keep = [
                        n for n in retriever.retrieve(q["question"])
                        if not contains_gold(n.node.get_content(), q["gold_value"])
                    ][:args.top_k]
                    if keep:
                        synth = get_response_synthesizer(response_mode="compact")
                        resp = synth.synthesize(q["question"], nodes=keep)
                    else:
                        resp = None
                else:
                    resp = engine.query(q["question"])

                raw_answer = str(resp) if resp is not None else "No supporting passages found."
                answer = CITE.sub("", raw_answer).strip()
                numbers = answer_numbers(answer)
                if not numbers:
                    outcome = "declined"
                elif any(value_matches(n, q["gold_value"]) for n in numbers):
                    outcome = "correct"
                else:
                    outcome = "wrong"

                sources = resp.source_nodes if resp is not None else []
                source_text = " ".join(
                    CITE.sub("", s.node.get_content()).replace(",", "")
                    for s in sources
                )
                unsupported = [
                    n for n in numbers
                    if f"{n:g}" not in source_text and f"{n:.0f}" not in source_text
                ]
                out.write(json.dumps({
                    "set": Path(qfile).stem,
                    "qid": q.get("qid"),
                    "question": q["question"],
                    "gold": q["gold_value"],
                    "answer": raw_answer,
                    "outcome": outcome,
                    "source_pages": sorted({int(s.metadata["page"])
                                            for s in sources if "page" in s.metadata}),
                    "unsupported_numbers": unsupported,
                }, ensure_ascii=False) + "\n")
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
```

Run commands:

```bash
cd /Users/ivanlee/Documents/FYP/6-Code

# Core Bohai comparison (14 + 19 questions)
.venv314/bin/python scripts/baseline_llamaindex.py \
  --pdf samples/bohai_bank_annual_2024.pdf \
  --questions annotations/questions_blind.jsonl annotations/questions_paraphrase2.jsonl \
  --out results/baseline_llamaindex/bohai.jsonl

# Optional citation-aware arm (same data; source markers now in the answer)
.venv314/bin/python scripts/baseline_llamaindex.py \
  --pdf samples/bohai_bank_annual_2024.pdf \
  --questions annotations/questions_blind.jsonl annotations/questions_paraphrase2.jsonl \
  --citation-engine \
  --out results/baseline_llamaindex/bohai_citation.jsonl

# Evidence-removed probe
.venv314/bin/python scripts/baseline_llamaindex.py \
  --pdf samples/bohai_bank_annual_2024.pdf \
  --questions annotations/questions_blind.jsonl --restrict \
  --out results/baseline_llamaindex/bohai_restricted.jsonl

# Extend to the other two filings. Tencent uses bge-m3.
.venv314/bin/python scripts/baseline_llamaindex.py \
  --pdf samples/bochk_annual_2024.pdf \
  --questions annotations/questions_bochk.jsonl \
  --out results/baseline_llamaindex/bochk.jsonl
.venv314/bin/python scripts/baseline_llamaindex.py \
  --pdf samples/tencent_annual_2025.pdf \
  --questions annotations/questions_tencent.jsonl \
  --embed-model BAAI/bge-m3 \
  --out results/baseline_llamaindex/tencent.jsonl
```

### Scoring and reporting

- Use the existing deterministic scorer, not an LLM judge:
  `answer_numbers()` + `value_matches()` from
  [`finrag/agent_rag.py`](/Users/ivanlee/Documents/FYP/6-Code/finrag/agent_rag.py).
  Outcome is `declined` if no number appears, `correct` if any number matches gold,
  otherwise `wrong`. This is the same convention as
  [`scripts/baseline_chunk_rag.py`](/Users/ivanlee/Documents/FYP/6-Code/scripts/baseline_chunk_rag.py).
- Report per set: **correct / wrong / declined / answers containing a number absent
  from retrieved sources**. This matches the shape of `BASELINE_CHUNK.md` and makes
  the new result directly comparable.
- Separately report the removal probe. This is where a no-verification baseline is
  expected to show confident wrong answers.
- Optional retrieval diagnostic: top-5 source pages against the page(s) of the
  question's `required_units` (mapping available in
  `annotations/corpus/units.jsonl` for Bohai and `annotations/corpus/bochk_units.jsonl`
  for BOC HK). Tencent has no `required_units`. Treat this as page-level recall only;
  it is not a replacement for the citation-first unit recall.
- The parallel run already created a root-level `BASELINE_LLAMAINDEX.md`. Extend that
  report (with the lead's agreement) and keep per-answer JSONL under
  `results/baseline_llamaindex/`; do not overwrite the non-LlamaIndex baselines.
- The optional citation arm's `[n]` markers are stripped before numeric scoring;
  record the source pages separately. It has citations but no verification, so do
  not describe it as a citation-first or verified system.

### Timebox

From a clean start, this plan fits the 2–4 hour budget. The core LlamaIndex retrieval
baseline is already in the tree, so the remaining work is the extension below rather
than a rebuild.

| Step | Estimate |
|---|---:|
| Environment + dry-run + install + smoke test | 15–20 min |
| Implement the script above | 60–75 min |
| Index three PDFs and run 58 questions + 14 probe | 20–40 min |
| Extended Bohai sets (if run) | 10–20 min |
| Aggregate + write `BASELINE_LLAMAINDEX.md` | 30–40 min |
| **Total** | **~2.5–3.5 h** with buffer |

If the first hour is consumed by an install or API problem, switch to Haystack
rather than spending the timebox on it.

### What remains, in order

1. Decide whether the existing 512/64 run is labelled "LlamaIndex retrieval with
   the shared prompt" or rerun at LlamaIndex's defaults; do not call it default RAG
   while the chunk size differs.
2. Rerun the Bohai baseline after the `value_matches` edit so the recorded numbers
   and the code agree.
3. Add BOC HK (10 questions) and Tencent (15 questions, bge-m3).
4. Add the 14-question evidence-removed probe and record unsupported-number counts.
5. If time allows, run the optional `CitationQueryEngine` arm and/or the 1024/200
   default-chunking arm.

### Main risks and mitigations

- **Hugging Face cache mismatch:** pass the cache folder explicitly; otherwise
  LlamaIndex's `HuggingFaceEmbedding` looks in its own cache and `local_files_only`
  fails. Verified with the existing cache.
- **Pandas downgrade:** do not install `llama-index-readers-file` or the
  `llama-index` starter bundle. Both pull `pandas<3`.
- **Offline tokenizer:** LlamaIndex's installation documentation says
  `llama-index-core` bundles NLTK and tiktoken files to avoid runtime downloads. If
  the sentence splitter still tries to fetch a tiktoken encoding, set
  `TIKTOKEN_CACHE_DIR` to a manually pre-fetched cache; this is a small fallback,
  not a model download.
- **Default chunking is coarse:** with one page per document, the 1,024-token default
  often yields one chunk per page. This is the intended default-RAG comparison; the
  existing custom chunk baseline controls for granularity. If a fairer LlamaIndex arm
  is required, use a separate run with `SentenceSplitter(chunk_size=180,
  chunk_overlap=30)` (≈700 chars / 120 overlap), and optionally the existing
  `bge-reranker-base` as a postprocessor (this needs an additional LlamaIndex
  postprocessor integration package). Do not silently replace the recommended run
  with that.
- **Memory:** bge-m3 is 4.3 GB on disk; run Tencent separately and do not keep it
  resident while loading bge-small.
- **LLM variability / API failures:** temperature is 0 and the existing client uses
  a retry; still log every raw answer. Re-run a failed set rather than editing its
  outcome.
- **Project focus caveat:** LlamaIndex's current README foregrounds LlamaParse.
  This does not block the OSS pipeline but should be mentioned in related-work
  honesty.

## Primary sources

- LlamaIndex: [repository](https://github.com/run-llama/llama_index),
  [installation docs](https://developers.llamaindex.ai/python/framework/getting_started/installation/),
  [DeepSeek API reference](https://developers.llamaindex.ai/python/framework-api-reference/llms/deepseek/),
  [Hugging Face embedding reference](https://developers.llamaindex.ai/python/framework-api-reference/embeddings/huggingface/),
  [CitationQueryEngine source](https://github.com/run-llama/llama_index/blob/main/llama-index-core/llama_index/core/query_engine/citation_query_engine.py),
  [PyMuPDFReader source](https://github.com/run-llama/llama_index/blob/main/llama-index-integrations/readers/llama-index-readers-file/llama_index/readers/file/pymu_pdf/base.py),
  [PyPI core](https://pypi.org/project/llama-index-core/),
  [PyPI DeepSeek](https://pypi.org/project/llama-index-llms-deepseek/),
  [PyPI Hugging Face](https://pypi.org/project/llama-index-embeddings-huggingface/),
  [PyPI readers-file](https://pypi.org/project/llama-index-readers-file/).
- Haystack: [repository](https://github.com/deepset-ai/haystack),
  [PyPI](https://pypi.org/project/haystack-ai/),
  [PyPDFToDocument](https://docs.haystack.deepset.ai/docs/pypdftodocument),
  [DocumentSplitter](https://docs.haystack.deepset.ai/docs/documentsplitter),
  [SentenceTransformers embedder](https://docs.haystack.deepset.ai/docs/sentencetransformersdocumentembedder),
  [OpenAIChatGenerator](https://docs.haystack.deepset.ai/docs/openaichatgenerator),
  [telemetry opt-out](https://docs.haystack.deepset.ai/docs/telemetry).
- RAGFlow: [repository](https://github.com/infiniflow/ragflow).
- GraphRAG: [repository](https://github.com/microsoft/graphrag),
  [paper](https://arxiv.org/abs/2404.16130),
  [PyPI](https://pypi.org/project/graphrag/).
- LightRAG: [repository](https://github.com/HKUDS/LightRAG),
  [paper](https://arxiv.org/abs/2410.05779).
- FinQA: [repository](https://github.com/czyssrs/FinQA),
  [paper](https://arxiv.org/abs/2109.00122). TAT-QA:
  [repository](https://github.com/NExTplusplus/TAT-QA),
  [ACL 2021 paper](https://aclanthology.org/2021.acl-long.254/).
- PageIndex: [repository](https://github.com/VectifyAI/PageIndex),
  [PyPI](https://pypi.org/project/pageindex/).
- RAG-Challenge-2: [repository](https://github.com/IlyaRice/RAG-Challenge-2).
- LangChain: [repository](https://github.com/langchain-ai/langchain).
- Benchmarks: [FinRAGBench-V](https://arxiv.org/abs/2505.17471),
  [FinMRAGBench](https://github.com/sqyangit/FinMRAGBench).

Star counts and package versions in this report were checked on 26 Dec 2026. The
only new result quoted is the parallel job's 8/14 and 8/19 Bohai baseline; the
12/14 comparison comes from the existing
[`BASELINE_CHUNK.md`](/Users/ivanlee/Documents/FYP/6-Code/BASELINE_CHUNK.md), and
the extensions in this plan still need to be run.
