#!/usr/bin/env python3
"""Selection-only reasoner: a stronger model chooses the row, code reads the value.

Retrieval first (top-8 rows), then the reasoner picks one by index and replies
JSON. The number is read from the chosen row's first numeric cell — no prose, no
arithmetic. Tests whether a stronger *selector* (but not a prose writer) closes
the paraphrase gap without the concept-set cost.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, value_matches  # noqa: E402
from finrag.llm import DeepSeekClient, parse_turn  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import UnitIndex  # noqa: E402

SETS = {"concept": "annotations/questions_blind.jsonl",
        "paraphrase A": "annotations/questions_paraphrase2.jsonl",
        "paraphrase B": "annotations/questions_paraphrase3.jsonl"}
PROMPT = """You are choosing which row of a financial report answers the question.

Question: {question}

Candidate rows:
{candidates}

Reply with ONE JSON object only: {{"choice": <number>}}.
Use the label and the numbers to pick the row that actually answers the question."""


def main() -> int:
    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    units = [SimpleNamespace(**u) for u in raw]
    npz = sorted(Path("annotations/vectors").rglob("*.npz"),
                 key=lambda p: p.stat().st_mtime)
    from sentence_transformers import CrossEncoder
    tools = Tools(units, vector_index=UnitIndex.load(npz[-1]) if npz else None,
                  reranker=CrossEncoder("BAAI/bge-reranker-base"))

    lines = ["# Selection-only reasoner", "",
             "Top-8 retrieved rows shown to `deepseek-reasoner`; it picks one by index and "
             "the number is read from that row by code.", ""]
    for name, path in SETS.items():
        questions = [q for q in load_jsonl(Path(path)) if q.get("gold_value") is not None]

        def ask(q):
            hits = tools.search_expanded(q["question"], k=8)
            listing = "\n".join(f"{i}. {h['quote'][:180]}" for i, h in enumerate(hits, 1))
            text, _u = DeepSeekClient(model="deepseek-reasoner").complete(
                [{"role": "user", "content": PROMPT.format(
                    question=q["question"], candidates=listing)}])
            turn = parse_turn(text) or {}
            choice = turn.get("choice")
            if not (isinstance(choice, int) and 1 <= choice <= len(hits)):
                return "declined"
            unit = tools._by_id.get(hits[choice - 1]["unit_id"])
            if unit is None or not unit.numbers:
                return "declined"
            return "correct" if value_matches(unit.numbers[0], q["gold_value"]) else "wrong"

        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(ask, questions))
        counts = Counter(outcomes)
        n = len(outcomes)
        lines += [f"## {name} ({n} questions)", "",
                  "| correct | wrong | declined | accuracy |", "|---|---|---|---|",
                  f"| {counts.get('correct',0)} | {counts.get('wrong',0)} | "
                  f"{counts.get('declined',0)} | {counts.get('correct',0)/n:.2f} |", ""]

    Path("SELECT_REASONER.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
