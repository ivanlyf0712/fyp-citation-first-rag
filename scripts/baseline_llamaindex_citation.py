#!/usr/bin/env python3
"""Baseline: LlamaIndex's CitationQueryEngine — citation-aware, not checked.

The same LlamaIndex index, but answered by the framework's built-in citation
query engine: it numbers the sources it used ([1], [2]) and answers with them.
There is still no verification and no withholding, so the pair isolates what
citation-aware retrieval alone contributes.
"""
from __future__ import annotations

import os
import sys
from collections import Counter
from pathlib import Path

import re

import pymupdf
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import answer_numbers, value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402

SETS = {"concept": "annotations/questions_blind.jsonl",
        "paraphrase": "annotations/questions_paraphrase2.jsonl"}
PROMPT = """Answer the question using the sources below. Cite sources inline as [1], [2].
Reply with one short sentence containing the figure.

{context_str}

Question: {query_str}
Answer:"""


def main() -> int:
    import llama_index.core as core
    from llama_index.core import Document, VectorStoreIndex
    from llama_index.core.node_parser import SentenceSplitter
    from llama_index.core.prompts import PromptTemplate
    from llama_index.embeddings.huggingface import HuggingFaceEmbedding
    from llama_index.llms.openai_like import OpenAILike
    from llama_index.core.query_engine import CitationQueryEngine

    embed = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")
    docs = []
    with pymupdf.open(Path("samples/bohai_bank_annual_2024.pdf")) as pdf:
        for page_no, page in enumerate(pdf, start=1):
            text = " ".join((page.get_text() or "").split())
            if text:
                docs.append(Document(text=text, metadata={"page": page_no}))
    index = VectorStoreIndex.from_documents(docs, embed_model=embed,
                                            transformations=[SentenceSplitter()],
                                            show_progress=False)
    llm = OpenAILike(model=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
                     api_base=os.environ["DEEPSEEK_BASE_URL"],
                     api_key=os.environ["DEEPSEEK_API_KEY"],
                     is_chat_model=True, temperature=0, max_tokens=300)
    engine = CitationQueryEngine.from_args(
        index, llm=llm, similarity_top_k=5,
        citation_qa_template=PromptTemplate(PROMPT), citation_chunk_size=1024)

    lines = ["# Baseline — LlamaIndex CitationQueryEngine", "",
             "Same index as the default-RAG baseline; citations are added by the "
             "framework; there is no numeric verification and no withholding.", ""]
    for name, path in SETS.items():
        questions = [q for q in load_jsonl(Path(path)) if q.get("gold_value") is not None]
        counts = Counter()
        rows = []
        for q in questions:
            try:
                response = engine.query(q["question"])
                text = str(response)
            except Exception as exc:                       # noqa: BLE001
                text = ""
            text = re.sub(r"\[\d+\]", " ", text)      # citation markers, not claims
            nums = answer_numbers(text)
            if not nums:
                outcome = "declined"
            elif any(value_matches(n, q["gold_value"]) for n in nums):
                outcome = "correct"
            else:
                outcome = "wrong"
            counts[outcome] += 1
            rows.append((q["question"], outcome))
        lines += [f"## {name} ({len(questions)} questions)", "",
                  "| correct | wrong | declined |", "|---|---|---|",
                  f"| {counts.get('correct',0)} | {counts.get('wrong',0)} | "
                  f"{counts.get('declined',0)} |", ""]
        for question, outcome in rows:
            lines.append(f"| {question[:55]} | {outcome} |")
        lines.append("")
    Path("BASELINE_LLAMAINDEX_CITATION.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:14]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
