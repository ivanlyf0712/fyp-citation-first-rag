#!/usr/bin/env python3
"""Base vs paraphrase-trained reranker on the same 29 paraphrase questions."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, rrf_fuse, value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import UnitIndex  # noqa: E402


def main() -> int:
    from sentence_transformers import CrossEncoder
    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    units = [SimpleNamespace(**u) for u in raw]
    npz = sorted(Path("annotations/vectors").rglob("*.npz"), key=lambda p: p.stat().st_mtime)
    tools = Tools(units, vector_index=UnitIndex.load(npz[-1]))
    questions = [q for q in load_jsonl(Path("annotations/questions_bohai_para29.jsonl"))
                 if q.get("gold_value") is not None]
    base = CrossEncoder("BAAI/bge-reranker-base")
    ft = CrossEncoder("models/reranker-paraphrase")

    def candidates(question):
        bm = [u for u in tools._bm25.ranked_docs(question, k=20) if u in tools._by_id]
        dense = [uid for uid, _s in tools.vector_index.search(question, k=20)
                 if uid in tools._by_id]
        return rrf_fuse([bm, dense])[:20]

    lines = ["# Reranker: base vs paraphrase-trained (29 paraphrase questions)", "",
             "Candidates: BM25 top-20 + dense top-20, RRF top-20; reranked by each model.", "",
             "| metric | base | paraphrase-trained |", "|---|---|---|"]
    hits = {"base": [0, 0], "ft": [0, 0]}
    for q in questions:
        cand = candidates(q["question"])
        for name, model in (("base", base), ("ft", ft)):
            scores = model.predict([(q["question"], tools._by_id[c].quote) for c in cand])
            top = [cand[i] for i in np.argsort(-np.asarray(scores))[:5]]
            nums = [n for c in top for n in (tools._by_id[c].numbers or [])]
            if nums and value_matches(nums[0], q["gold_value"]):
                hits[name][0] += 1
            if any(value_matches(n, q["gold_value"]) for n in nums):
                hits[name][1] += 1
    lines.append(f"| top-1 value correct | {hits['base'][0]}/29 | {hits['ft'][0]}/29 |")
    lines.append(f"| value in top-5 | {hits['base'][1]}/29 | {hits['ft'][1]}/29 |")
    Path("reports/RERANKER_PARAPHRASE.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
