#!/usr/bin/env python3
"""Run several systems on the 65-question Bohai set, saving answers + evidence.

    python scripts/compare_systems.py --system agent
    python scripts/compare_systems.py --system agent_nocheck
    python scripts/compare_systems.py --system chunk
    python scripts/compare_systems.py --system llamaindex
    python scripts/compare_systems.py --system llama_citation
    python scripts/compare_systems.py --system clip

Each writes results/compare_<system>.jsonl: qid, answer, quotes, correct.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, answer_numbers, run, value_matches  # noqa: E402
from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.retrieve import Bm25Index, Chunk  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import UnitIndex  # noqa: E402

PDF = Path("samples/bohai_bank_annual_2024.pdf")
QS = Path("annotations/questions_bohai_65.jsonl")
OUT = Path("results")


def correct(answer_text: str, gold: float) -> bool:
    nums = answer_numbers(answer_text)
    return any(value_matches(n, gold) for n in nums)


def load_env():
    """Environment comes from the shell (source corpchat .env); nothing to do."""
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", required=True)
    ap.add_argument("--questions", default="annotations/questions_bohai_65.jsonl")
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    system = args.system
    log = load_env()
    OUT.mkdir(exist_ok=True)
    questions = load_jsonl(Path(args.questions))

    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    units = [SimpleNamespace(**u) for u in raw]
    npz = sorted(Path("annotations/vectors").rglob("*.npz"),
                 key=lambda p: p.stat().st_mtime)
    from sentence_transformers import CrossEncoder
    tools = Tools(units, vector_index=UnitIndex.load(npz[-1]) if npz else None,
                  reranker=CrossEncoder("BAAI/bge-reranker-base"))

    if system in ("agent", "agent_nocheck"):
        def one(q):
            result = run(q["question"], DeepSeekClient(), tools,
                         enforce=(system == "agent"))
            text = result["answer"] or result.get("draft", "")
            quotes = [tools._by_id[c].quote[:400] for c in result["citations"]
                      if c in tools._by_id]
            return {"qid": q["qid"], "answer": text, "quotes": quotes,
                    "correct": correct(text, q["gold_value"])}

        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(one, questions))

    elif system == "chunk":
        chunks = []
        with pymupdf.open(PDF) as doc:
            for page_no, page in enumerate(doc, start=1):
                text = " ".join((page.get_text() or "").split())
                for start in range(0, len(text), 580):
                    piece = text[start:start + 700]
                    if len(piece) > 120:
                        chunks.append({"id": f"p{page_no}-{start}", "page": page_no,
                                       "text": piece})
        bm25 = Bm25Index()
        for c in chunks:
            bm25.add(Chunk(doc_id=c["id"], page=c["page"], text=c["text"]))
        bm25.finalize()
        from finrag.vectors import _model
        from finrag.agent_rag import rrf_fuse
        model = _model("BAAI/bge-small-en-v1.5")
        matrix = model.encode([c["text"] for c in chunks], batch_size=64,
                              normalize_embeddings=True, convert_to_numpy=True,
                              show_progress_bar=False).astype(np.float32)
        by_id = {c["id"]: c for c in chunks}
        PROMPT = ("Answer the question from these passages of an annual report. "
                  "Reply with one short sentence containing the figure.\n\n"
                  "{passages}\n\nQuestion: {question}")

        def one(q):
            bm = bm25.ranked_docs(q["question"], k=40)
            qv = model.encode([q["question"]], normalize_embeddings=True,
                              convert_to_numpy=True)[0].astype(np.float32)
            dense = [chunks[i]["id"] for i in np.argsort(-(matrix @ qv))[:40]]
            fused = rrf_fuse([bm, dense])[:20]
            scores = tools.reranker.predict([(q["question"], by_id[u]["text"]) for u in fused])
            top = [fused[i] for i in np.argsort(-np.asarray(scores))[:5]]
            passages = "\n\n".join(f"[p{by_id[u]['page']}] {by_id[u]['text']}" for u in top)
            text, _u = DeepSeekClient().complete(
                [{"role": "user", "content": PROMPT.format(passages=passages,
                                                           question=q["question"])}])
            return {"qid": q["qid"], "answer": text, "quotes": [by_id[u]["text"] for u in top],
                    "correct": correct(text, q["gold_value"])}

        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(one, questions))

    elif system in ("llamaindex", "llama_citation"):
        from llama_index.core import Document, VectorStoreIndex
        from llama_index.core.node_parser import SentenceSplitter
        from llama_index.embeddings.huggingface import HuggingFaceEmbedding
        embed = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")
        docs = []
        with pymupdf.open(PDF) as pdf:
            for page_no, page in enumerate(pdf, start=1):
                text = " ".join((page.get_text() or "").split())
                if text:
                    docs.append(Document(text=text, metadata={"page": page_no}))
        index = VectorStoreIndex.from_documents(docs, embed_model=embed,
                                                transformations=[SentenceSplitter()],
                                                show_progress=False)
        if system == "llamaindex":
            from llama_index.llms.openai_like import OpenAILike
            llm = OpenAILike(model=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
                             api_base=os.environ["DEEPSEEK_BASE_URL"],
                             api_key=os.environ["DEEPSEEK_API_KEY"],
                             is_chat_model=True, temperature=0, max_tokens=300)
            query_engine = index.as_query_engine(llm=llm, similarity_top_k=5)

            def one(q):
                resp = query_engine.query(q["question"])
                text = str(resp)
                quotes = [n.text[:400] for n in resp.source_nodes]
                return {"qid": q["qid"], "answer": text, "quotes": quotes,
                        "correct": correct(text, q["gold_value"])}
        else:
            from llama_index.core.prompts import PromptTemplate
            from llama_index.core.query_engine import CitationQueryEngine
            from llama_index.llms.openai_like import OpenAILike
            import re
            llm = OpenAILike(model=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
                             api_base=os.environ["DEEPSEEK_BASE_URL"],
                             api_key=os.environ["DEEPSEEK_API_KEY"],
                             is_chat_model=True, temperature=0, max_tokens=300)
            engine = CitationQueryEngine.from_args(
                index, llm=llm, similarity_top_k=5, citation_chunk_size=1024)

            def one(q):
                resp = engine.query(q["question"])
                text = re.sub(r"\[\d+\]", " ", str(resp))
                quotes = [n.text[:400] for n in getattr(resp, "source_nodes", [])]
                return {"qid": q["qid"], "answer": text, "quotes": quotes,
                        "correct": correct(text, q["gold_value"])}

        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(one, questions))

    elif system == "clip":
        from transformers import CLIPModel, CLIPProcessor
        from PIL import Image
        import torch
        cache = Path("annotations/clip_pages.npz")
        if cache.exists():
            data = np.load(cache, allow_pickle=True)
            page_vecs, texts = data["vecs"], list(data["texts"])
        else:
            model_id = "openai/clip-vit-base-patch32"
            model = CLIPModel.from_pretrained(model_id)
            processor = CLIPProcessor.from_pretrained(model_id)
            pil, texts = [], []
            with pymupdf.open(PDF) as pdf:
                for page in pdf:
                    pix = page.get_pixmap(dpi=72)
                    pil.append(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
                    texts.append(" ".join((page.get_text() or "").split())[:3000])
            vecs = []
            with torch.no_grad():
                for start in range(0, len(pil), 16):
                    inputs = processor(images=pil[start:start + 16], return_tensors="pt")
                    vecs.append(model.get_image_features(**inputs).pooler_output)
            page_vecs = torch.cat(vecs).numpy()
            page_vecs = page_vecs / np.linalg.norm(page_vecs, axis=1, keepdims=True)
            np.savez(cache, vecs=page_vecs, texts=np.array(texts, dtype=object))
            model = None
        # re-load CLIP for text embeddings
        model_id = "openai/clip-vit-base-patch32"
        from transformers import CLIPModel as _CM, CLIPProcessor as _CP
        cm = _CM.from_pretrained(model_id); cp = _CP.from_pretrained(model_id)
        import torch
        PROMPT = ("Answer the question from these pages of an annual report. "
                  "Reply with one short sentence containing the figure.\n\n"
                  "{pages}\n\nQuestion: {question}")

        def one(q):
            with torch.no_grad():
                inp = cp(text=[q["question"]], return_tensors="pt", padding=True)
                qv = cm.get_text_features(**inp).pooler_output.numpy()[0]
                qv = qv / np.linalg.norm(qv)
            top = np.argsort(-(page_vecs @ qv))[:3]
            passages = "\n\n".join(f"[page {int(p)+1}] {texts[int(p)]}" for p in top)
            text, _u = DeepSeekClient().complete(
                [{"role": "user", "content": PROMPT.format(pages=passages, question=q["question"])}])
            return {"qid": q["qid"], "answer": text,
                    "quotes": [texts[int(p)] for p in top],
                    "correct": correct(text, q["gold_value"])}

        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(one, questions))
    else:
        raise SystemExit(f"unknown system {system}")

    path = OUT / f"compare_{system}{args.tag}.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    n = len(rows)
    print(f"{system}: {sum(r['correct'] for r in rows)}/{n} correct → {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
