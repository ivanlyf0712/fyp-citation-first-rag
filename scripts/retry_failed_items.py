#!/usr/bin/env python3
"""Re-run individual flagged items and save the artefacts."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, run, score_answer  # noqa: E402
from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import UnitIndex  # noqa: E402

IDS = ["PB05", "PB07", "PB02", "L02"]


def main() -> int:
    from sentence_transformers import CrossEncoder
    units = [SimpleNamespace(**u) for u in
             attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))]
    npz = sorted(Path("annotations/vectors").rglob("*.npz"), key=lambda p: p.stat().st_mtime)
    tools = Tools(units, vector_index=UnitIndex.load(npz[-1]),
                  reranker=CrossEncoder("BAAI/bge-reranker-base"))
    qs = {q["qid"]: q for q in load_jsonl(Path("annotations/questions_bohai_65_v5.jsonl"))}
    rows = []
    for qid in IDS:
        q = qs[qid]
        result = run(q["question"], DeepSeekClient(), tools)
        outcome = score_answer(result, q["gold_value"], q.get("acceptable_alternatives"))
        rows.append({"qid": qid, "question": q["question"], "gold": q["gold_value"],
                     "outcome": outcome, "answer": result["answer"],
                     "draft": result["draft"], "citations": result["citations"],
                     "failures": result["verification"]["failures"]})
        print(qid, outcome, (result["answer"] or "")[:80], flush=True)
    Path("results/individual_retries.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
