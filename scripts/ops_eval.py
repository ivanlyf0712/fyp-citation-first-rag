#!/usr/bin/env python3
"""Evaluate sum / rank / find-all questions against structured gold."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, answer_numbers, run, value_matches  # noqa: E402
from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import UnitIndex  # noqa: E402


def main() -> int:
    from sentence_transformers import CrossEncoder
    units = [SimpleNamespace(**u) for u in
             attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))]
    npz = sorted(Path("annotations/vectors").rglob("*.npz"), key=lambda p: p.stat().st_mtime)
    tools = Tools(units, vector_index=UnitIndex.load(npz[-1]),
                  reranker=CrossEncoder("BAAI/bge-reranker-base"))
    questions = load_jsonl(Path("annotations/questions_ops.jsonl"))
    rows = []
    for q in questions:
        result = run(q["question"], DeepSeekClient(), tools)
        answer = result["answer"] or result["draft"]
        nums = answer_numbers(answer)
        if q["type"] == "sum":
            ok = bool(result["verification"]["accepted"]) and any(
                value_matches(n, q["gold_value"]) for n in nums)
        elif q["type"] == "rank":
            seq = [n for n in nums if any(value_matches(n, g) for g in q["gold_order"])]
            ok = len(seq) >= len(q["gold_order"]) and all(
                value_matches(seq[i], q["gold_order"][i]) for i in range(len(q["gold_order"])))
        else:                                            # find_all
            ok = all(any(value_matches(n, g) for n in nums) for g in q["gold_values"])
        rows.append({"qid": q["qid"], "type": q["type"], "correct": ok,
                     "answer": answer[:200], "verification": result["verification"]["status"],
                     "computation": result.get("computation")})
        print(q["qid"], ok, result["verification"]["status"], answer[:80], flush=True)
    Path("OPS.md").write_text("# Sum / rank / find-all\n\n" +
        "\n".join(f"- {r['qid']} ({r['type']}): {'ok' if r['correct'] else 'FAIL'} "
                  f"| verification {r['verification']} | {r['answer'][:120]}" for r in rows) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
