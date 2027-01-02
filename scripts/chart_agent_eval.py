#!/usr/bin/env python3
"""End-to-end chart questions: agent finds the figure, calls read_chart, answers."""
from __future__ import annotations

import os
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, answer_numbers, run, value_matches  # noqa: E402
from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.ui import crop_region  # noqa: E402
from finrag.vision import read_chart_image  # noqa: E402

PDF = Path("samples/bochk_annual_2024.pdf")


def main() -> int:
    from sentence_transformers import CrossEncoder
    api_key = os.environ["DEEPSEEK_API_KEY"]
    units = [SimpleNamespace(**u) for u in
             attach_sections(load_jsonl(Path("annotations/corpus/bochk_units.jsonl")))]

    def vision(unit):
        image = crop_region(PDF.parent, PDF.name, unit.page, unit.bbox, dpi=140, pad=0)
        return read_chart_image(image, api_key)

    tools = Tools(units, reranker=CrossEncoder("BAAI/bge-reranker-base"), vision=vision)
    questions = load_jsonl(Path("annotations/questions_charts.jsonl"))
    rows = []
    for q in questions:
        result = run(q["question"], DeepSeekClient(), tools)
        answer = result["answer"] or result["draft"]
        nums = answer_numbers(answer)
        outcome = ("correct" if any(value_matches(n, q["gold_value"]) for n in nums)
                   else "wrong" if nums else "declined")
        calls = [t["tool"] for t in result["trace"]]
        rows.append({"qid": q["qid"], "question": q["question"], "outcome": outcome,
                     "answer": answer[:200], "tools": calls,
                     "verification": result["verification"]["status"]})
        print(q["qid"], outcome, calls, answer[:80], flush=True)
    c = Counter(r["outcome"] for r in rows)
    lines = ["# Chart questions end-to-end (agent + read_chart)", "",
             "| outcome | count |", "|---|---|"]
    for k in ("correct", "wrong", "declined"):
        lines.append(f"| {k} | {c.get(k, 0)} |")
    lines += ["", "| qid | outcome | tools | answer |", "|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['qid']} | {r['outcome']} | {r['tools']} | "
                     f"{r['answer'][:80].replace('|', '/')} |")
    Path("reports/CHART_AGENT.md").write_text("\n".join(lines) + "\n")
    print(c)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
