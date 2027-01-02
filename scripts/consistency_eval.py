#!/usr/bin/env python3
"""Self-consistency: ask three times, keep only answers that agree.

The bottleneck is selection. A larger model is one answer to that; another is
variance: if three independent samples pick the same value, that value is more
likely right, and a disagreement can be turned into a refusal instead of a wrong
answer.

    python scripts/consistency_eval.py --n 3
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, run, value_matches  # noqa: E402
from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import UnitIndex  # noqa: E402

SETS = {"concept": "annotations/questions_blind.jsonl",
        "paraphrase": "annotations/questions_paraphrase2.jsonl"}


def first_number(result: dict) -> float | None:
    nums = result["verification"]["numbers"]
    return nums[0] if nums else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--temperature", type=float, default=0.7)
    args = ap.parse_args()

    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    units = [SimpleNamespace(**u) for u in raw]
    npz = sorted(Path("annotations/vectors").rglob("*.npz"),
                 key=lambda p: p.stat().st_mtime)
    from sentence_transformers import CrossEncoder
    tools = Tools(units, vector_index=UnitIndex.load(npz[-1]) if npz else None,
                  reranker=CrossEncoder("BAAI/bge-reranker-base"))

    lines = ["# Self-consistency", "",
             f"{args.n} samples per question, temperature {args.temperature}. "
             "A value needs at least two agreeing samples to be shown.", ""]
    for name, path in SETS.items():
        questions = [q for q in load_jsonl(Path(path)) if q.get("gold_value") is not None]

        def ask(q):
            values = []
            for _ in range(args.n):
                client = DeepSeekClient(temperature=args.temperature)
                result = run(q["question"], client, tools, enforce=False)
                values.append(first_number(result))
            counts = Counter(v for v in values if v is not None)
            agreed = None
            if counts and counts.most_common(1)[0][1] >= 2:
                agreed = counts.most_common(1)[0][0]
            if agreed is None:
                outcome = "disagreed" if any(v is not None for v in values) else "declined"
            else:
                outcome = "correct" if value_matches(agreed, q["gold_value"]) else "wrong"
            return {"qid": q["qid"], "outcome": outcome, "values": values,
                    "gold": q["gold_value"]}

        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(ask, questions))

        counts = Counter(r["outcome"] for r in rows)
        covered = counts.get("correct", 0) + counts.get("wrong", 0)
        n = len(rows)
        lines += [f"## {name} ({n} questions)", "",
                  "| correct | wrong | disagreed | declined | coverage | accuracy when shown |",
                  "|---|---|---|---|---|---|",
                  f"| {counts.get('correct',0)} | {counts.get('wrong',0)} | "
                  f"{counts.get('disagreed',0)} | {counts.get('declined',0)} | "
                  f"{covered/n:.2f} | "
                  f"{(counts.get('correct',0)/covered if covered else 0):.2f} |", ""]
        for r in rows:
            lines.append(f"| {r['qid']} | {r['outcome']} | {r['gold']:,.0f} | {r['values']} |")
        lines.append("")

    Path("reports/CONSISTENCY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:14]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
