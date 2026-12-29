#!/usr/bin/env python3
"""External validation: run the agent on the open FinanceBench questions."""
from __future__ import annotations

import argparse
import json
import re
import sys

import numpy as np
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, answer_numbers, run, score_answer, value_matches  # noqa: E402
from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import UnitIndex  # noqa: E402

FIN = Path("annotations/external/financebench.jsonl")
UNITS = Path("annotations/corpus/financebench")


def safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name)[:80]


def gold_number(text: str) -> float | None:
    match = re.search(r"[-+]?\$?\s?\d[\d,]*(?:\.\d+)?", text)
    if not match:
        return None
    return float(match.group(0).replace("$", "").replace(",", "").strip())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    from sentence_transformers import CrossEncoder
    reranker = CrossEncoder("BAAI/bge-reranker-base")

    rows = [json.loads(l) for l in FIN.read_text().splitlines()]
    groups: dict[str, list] = {}
    for r in rows:
        gold = gold_number(r["answer"])
        if gold is None:
            continue                       # qualitative answers are not scored here
        groups.setdefault(r["doc_name"], []).append((r, gold))

    out = Counter()
    per_doc = []
    all_rows = []
    for i, (doc, items) in enumerate(sorted(groups.items()), start=1):
        path = UNITS / f"{safe(doc)}_units.jsonl"
        if not path.exists():
            continue
        units = [SimpleNamespace(**u) for u in attach_sections(load_jsonl(path))]
        if not units:
            print(f"[{i}/{len(groups)}] {doc}: no units, skipped", flush=True)
            continue
        cache = Path("annotations/vectors/financebench") / f"{safe(doc)}.npz"
        vector_index = None
        if cache.exists():
            data = np.load(cache, allow_pickle=True)
            vector_index = UnitIndex(list(data["unit_ids"]),
                                     data["vectors"].astype(np.float32))
        tools = Tools(units, reranker=reranker, vector_index=vector_index)

        def ask(item):
            r, gold = item
            result = run(r["question"], DeepSeekClient(), tools)
            numbers = answer_numbers(result["answer"] or result["draft"])
            if not numbers:
                outcome = "declined" if result["verification"]["status"] == "declined" else "rejected"
            elif any(value_matches(n, gold) for n in numbers):
                outcome = "correct" if result["verification"]["accepted"] else "withheld_correct"
            else:
                outcome = "wrong"
            return {"id": r["financebench_id"], "doc": doc, "gold": gold,
                    "outcome": outcome, "answer": (result["answer"] or "")[:200],
                    "draft": (result.get("draft") or "")[:200],
                    "verification": result["verification"]["status"],
                    "failures": result["verification"]["failures"][:2],
                    "citations": result["citations"][:3]}

        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(ask, items))
        c = Counter(x["outcome"] for x in results)
        out.update(c)
        per_doc.append((doc, dict(c)))
        all_rows.extend(results)
        print(f"[{i}/{len(groups)}] {doc}: {dict(c)}", flush=True)

    lines = ["# FinanceBench (open subset) — external validation", "",
             f"Numeric questions with a downloaded document: "
             f"{sum(out.values())}; {len(per_doc)} documents parsed.", "",
             "| outcome | count |", "|---|---|"]
    for k in ("correct", "withheld_correct", "wrong", "rejected", "declined"):
        lines.append(f"| {k} | {out.get(k, 0)} |")
    Path("FINANCEBENCH.md").write_text("\n".join(lines) + "\n")
    Path("results/financebench_eval.jsonl").write_text(
        "\n".join(json.dumps(r) for r in all_rows) + "\n")
    from collections import Counter as C2
    why = C2(f[:40] for r in all_rows if r["outcome"] == "withheld_correct"
             for f in r["failures"])
    print("withheld failure categories:", why.most_common(6))
    print("dense index used for", sum(1 for r in all_rows), "rows")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
