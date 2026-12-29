#!/usr/bin/env python3
"""External validation: run the agent on the open FinanceBench questions."""
from __future__ import annotations

import json
import re
import sys

import numpy as np
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, run  # noqa: E402
from finrag.financebench import OUTCOMES, numeric_gold, score_outcome  # noqa: E402
from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import UnitIndex  # noqa: E402

FIN = Path("annotations/external/financebench.jsonl")
UNITS = Path("annotations/corpus/financebench")


def safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name)[:80]


def main() -> int:
    from sentence_transformers import CrossEncoder
    reranker = CrossEncoder("BAAI/bge-reranker-base")

    rows = [json.loads(l) for l in FIN.read_text().splitlines()]
    groups: dict[str, list] = {}
    numeric_total = 0
    for r in rows:
        gold = numeric_gold(r["answer"])
        if gold is None:
            continue                       # qualitative answers are not scored here
        numeric_total += 1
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
            text = result["answer"] or result["draft"]
            outcome = score_outcome(
                text, gold, accepted=result["verification"]["accepted"],
                status=result["verification"]["status"])
            return {"id": r["financebench_id"], "doc": doc, "gold": gold,
                    "gold_text": r["answer"], "question_type": r.get("question_type", ""),
                    "outcome": outcome, "answer": result["answer"] or "",
                    "draft": result.get("draft") or "",
                    "verification": result["verification"]["status"],
                    "failures": result["verification"]["failures"],
                    "citations": result["citations"]}

        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(ask, items))
        c = Counter(x["outcome"] for x in results)
        out.update(c)
        per_doc.append((doc, dict(c)))
        all_rows.extend(results)
        print(f"[{i}/{len(groups)}] {doc}: {dict(c)}", flush=True)

    lines = ["# FinanceBench (open subset) — external validation", "",
             f"Numeric questions in the open set: {numeric_total}; with a parsed "
             f"document: {sum(out.values())} across {len(per_doc)} documents. "
             "Only questions whose gold answer is a single quantity are scored; "
             "prose gold answers have no single number to check.", "",
             "| outcome | count |", "|---|---|"]
    for k in OUTCOMES:
        lines.append(f"| {k} | {out.get(k, 0)} |")
    Path("reports/FINANCEBENCH.md").write_text("\n".join(lines) + "\n")
    Path("results/financebench_eval.jsonl").write_text(
        "\n".join(json.dumps(r) for r in all_rows) + "\n")
    why = Counter(f[:40] for r in all_rows if r["outcome"] == "withheld_correct"
                  for f in r["failures"])
    print("withheld failure categories:", why.most_common(6))
    print("dense index used for", sum(1 for r in all_rows), "rows")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
