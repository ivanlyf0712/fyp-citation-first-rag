#!/usr/bin/env python3
"""Breadth test: one auto label question per row set, across all filings."""
from __future__ import annotations

import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, answer_numbers, run, score_answer, value_matches  # noqa: E402
from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402


def units_path(stem: str):
    for candidate in (Path(f"annotations/corpus/{stem}.jsonl"),
                      Path(f"annotations/corpus/extra/{stem}.jsonl")):
        if candidate.exists():
            return candidate
    return None


def main() -> int:
    from sentence_transformers import CrossEncoder
    reranker = CrossEncoder("BAAI/bge-reranker-base")
    questions = load_jsonl(Path("annotations/questions_corpus_auto.jsonl"))
    by_doc: dict[str, list] = {}
    for q in questions:
        stem = q["qid"].rsplit("-", 1)[0]
        by_doc.setdefault(stem, []).append(q)
    print(f"{len(by_doc)} docs, {len(questions)} questions", flush=True)

    outcomes = Counter()
    per_doc = []
    for i, (stem, qs) in enumerate(sorted(by_doc.items()), start=1):
        path = units_path(stem)
        if path is None:
            continue
        units = [SimpleNamespace(**u) for u in attach_sections(load_jsonl(path))]
        tools = Tools(units, reranker=reranker)

        def ask(q):
            result = run(q["question"], DeepSeekClient(), tools)
            outcome = score_answer(result, q["gold_value"], q.get("acceptable_alternatives"))
            return {"qid": q["qid"], "outcome": outcome,
                    "answer": (result.get("answer") or "")[:100]}

        with ThreadPoolExecutor(max_workers=3) as pool:
            rows = list(pool.map(ask, qs))
        c = Counter(r["outcome"] for r in rows)
        outcomes.update(c)
        per_doc.append((stem, dict(c)))
        print(f"[{i}/{len(by_doc)}] {stem}: {dict(c)}", flush=True)

    lines = ["# Multi-filing breadth test (auto label questions)", "",
             f"{len(questions)} questions across {len(per_doc)} filings.", "",
             "| outcome | count |", "|---|---|"]
    for key in ("correct", "wrong", "rejected", "declined", "no_hit"):
        lines.append(f"| {key} | {outcomes.get(key, 0)} |")
    lines += ["", "| filing | outcomes |", "|---|---|"]
    for stem, c in per_doc:
        lines.append(f"| {stem} | {c} |")
    Path("CORPUS_AUTO_EVAL.md").write_text("\n".join(lines) + "\n")
    Path("results/corpus_auto_rows.jsonl").write_text("\n".join(
        json.dumps(r) for r in rows) + "\n")
    print("done", outcomes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
