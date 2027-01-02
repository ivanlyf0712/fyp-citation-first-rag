#!/usr/bin/env python3
"""Model-free selection: can retrieval alone pick the right row?

Three selectors with no LLM in the loop:
  * reranker top-1 among the retrieved rows (bge-reranker on the question)
  * label-embedding top-1 (bge-small nearest row label)
  * BM25 top-1 row

If a selector alone reaches the gold value, the model is not needed for that
question; where they fail, the LLM's contribution is visible.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import UnitIndex, _model  # noqa: E402

SETS = {"concept": "annotations/questions_blind.jsonl",
        "paraphrase A": "annotations/questions_paraphrase2.jsonl",
        "paraphrase B": "annotations/questions_paraphrase3.jsonl"}


def first_value(unit) -> float | None:
    return unit.numbers[0] if getattr(unit, "numbers", None) else None


def main() -> int:
    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    units = [SimpleNamespace(**u) for u in raw]
    rows = [u for u in units if getattr(u, "source", "") == "docling-row"]
    npz = sorted(Path("annotations/vectors").rglob("*.npz"),
                 key=lambda p: p.stat().st_mtime)
    from sentence_transformers import CrossEncoder
    reranker = CrossEncoder("BAAI/bge-reranker-base")
    tools = Tools(units, vector_index=UnitIndex.load(npz[-1]) if npz else None,
                  reranker=reranker)
    model = _model("BAAI/bge-small-en-v1.5")

    labels = {}
    for u in rows:
        labels.setdefault(u.quote.split(" | ")[0].strip().lower(), u)
    label_vec = model.encode(list(labels.keys()), normalize_embeddings=True,
                             convert_to_numpy=True)

    lines = ["# Model-free selectors", "",
             "Top-1 accuracy on the gold value (oracle: the value is in the row's "
             "first numeric cell).", "",
             "| set | n | reranker top-1 | label-embedding top-1 | BM25 top-1 |",
             "|---|---|---|---|---|"]
    for name, path in SETS.items():
        questions = [q for q in load_jsonl(Path(path)) if q.get("gold_value") is not None]
        hits = Counter()
        for q in questions:
            # reranker top-1 among the expanded search results
            results = tools.search_expanded(q["question"], k=8)
            if results:
                best = results[0]
                unit = tools._by_id.get(best["unit_id"])
                if unit and first_value(unit) is not None and value_matches(first_value(unit), q["gold_value"]):
                    hits["rerank"] += 1
            # label-embedding top-1
            qv = model.encode([q["question"]], normalize_embeddings=True,
                              convert_to_numpy=True)[0]
            idx = int(np.argmax(label_vec @ qv))
            unit = labels[list(labels)[idx]]
            if first_value(unit) is not None and value_matches(first_value(unit), q["gold_value"]):
                hits["label"] += 1
            # BM25 top-1 row
            bm = tools.search_bm25(q["question"], k=1)
            if bm:
                unit = tools._by_id.get(bm[0]["unit_id"])
                if unit and first_value(unit) is not None and value_matches(first_value(unit), q["gold_value"]):
                    hits["bm25"] += 1
        n = len(questions)
        lines.append(f"| {name} | {n} | {hits['rerank']/n:.2f} | "
                     f"{hits['label']/n:.2f} | {hits['bm25']/n:.2f} |")
    Path("reports/SELECTORS.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
