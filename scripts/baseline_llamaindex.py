#!/usr/bin/env python3
"""Baseline: LlamaIndex's default RAG over the same report.

A widely used open-source framework, default settings: page documents →
SentenceSplitter → vector index with the same embedding model → top-5 retriever
→ the same chat model and answer prompt as the chunk baseline.

    python scripts/baseline_llamaindex.py
"""
from __future__ import annotations

import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pymupdf
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import answer_numbers, value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402

PDF = Path("samples/bohai_bank_annual_2024.pdf")
SETS = {"concept": "annotations/questions_blind.jsonl",
        "paraphrase": "annotations/questions_paraphrase2.jsonl"}
PROMPT = """Answer the question from these passages of an annual report.
Reply with one short sentence containing the figure.

{passages}

Question: {question}"""


def main() -> int:
    from llama_index.core import Document, VectorStoreIndex
    from llama_index.core.node_parser import SentenceSplitter
    from llama_index.embeddings.huggingface import HuggingFaceEmbedding

    import os

    embed = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")
    docs = []
    with pymupdf.open(PDF) as pdf:
        for page_no, page in enumerate(pdf, start=1):
            text = " ".join((page.get_text() or "").split())
            if text:
                docs.append(Document(text=text, metadata={"page": page_no}))
    print(f"{len(docs)} pages → LlamaIndex default SentenceSplitter")
    splitter = SentenceSplitter()          # LlamaIndex defaults: 1024 tokens / 200 overlap
    index = VectorStoreIndex.from_documents(docs, embed_model=embed, transformations=[splitter],
                                            show_progress=False)
    retriever = index.as_retriever(similarity_top_k=5)
    print("index built")

    def ask(job):
        question, gold = job
        nodes = retriever.retrieve(question)
        passages = "\n\n".join(f"[p{n.metadata.get('page')}] {n.text[:1500]}" for n in nodes)
        response = requests.post(
            f"{os.environ['DEEPSEEK_BASE_URL'].rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {os.environ['DEEPSEEK_API_KEY']}"},
            json={"model": os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
                  "temperature": 0, "max_tokens": 300,
                  "messages": [{"role": "user", "content": PROMPT.format(
                      passages=passages, question=question)}]},
            timeout=120)
        response.raise_for_status()
        text = response.json()["choices"][0]["message"]["content"]
        nums = answer_numbers(text)
        if not nums:
            outcome = "declined"
        elif any(value_matches(n, gold) for n in nums):
            outcome = "correct"
        else:
            outcome = "wrong"
        return {"question": question, "outcome": outcome, "answer": text[:90]}

    lines = ["# Baseline — LlamaIndex default RAG", "",
             f"{len(docs)} page documents, LlamaIndex default SentenceSplitter, "
             "`bge-small-en-v1.5` vector index, top-5 (no reranker, no expansion).", ""]
    for name, path in SETS.items():
        questions = [(q["question"], q["gold_value"])
                     for q in load_jsonl(Path(path)) if q.get("gold_value")]
        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(ask, questions))
        counts = Counter(r["outcome"] for r in rows)
        lines += [f"## {name} ({len(rows)} questions)", "",
                  "| correct | wrong | declined |", "|---|---|---|",
                  f"| {counts.get('correct',0)} | {counts.get('wrong',0)} | "
                  f"{counts.get('declined',0)} |", ""]
        for r in rows:
            lines.append(f"| {r['question'][:55]} | {r['outcome']} |")
        lines.append("")
    Path("reports/BASELINE_LLAMAINDEX.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:14]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
