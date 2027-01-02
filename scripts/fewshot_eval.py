#!/usr/bin/env python3
"""Few-shot examples: show the model how other questions map to rows.

The failure is vocabulary: a question says "what did it cost to run the business"
and the row says "Operating expenses". For each question we retrieve the three
most similar annotated questions (embeddings), show their question and the row
that answered it, and otherwise run the normal agent.

Evaluated on the paraphrase sets only; examples come from the label-derived and
concept sets, so no evaluation question is among its own examples.
"""
from __future__ import annotations

import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, run, score_answer  # noqa: E402
from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import UnitIndex, _model  # noqa: E402

BANK = ["annotations/questions.jsonl", "annotations/questions_blind.jsonl"]
EVAL = {"paraphrase A": "annotations/questions_paraphrase2.jsonl",
        "paraphrase B": "annotations/questions_paraphrase3.jsonl"}


def main() -> int:
    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    units = {u["unit_id"]: SimpleNamespace(**u) for u in raw}
    objects = list(units.values())
    npz = sorted(Path("annotations/vectors").rglob("*.npz"),
                 key=lambda p: p.stat().st_mtime)
    from sentence_transformers import CrossEncoder
    tools = Tools(objects, vector_index=UnitIndex.load(npz[-1]) if npz else None,
                  reranker=CrossEncoder("BAAI/bge-reranker-base"))

    bank = []
    for path in BANK:
        for q in load_jsonl(Path(path)):
            if q.get("required_units") and q["required_units"][0] in units:
                row = units[q["required_units"][0]]
                bank.append({"question": q["question"], "row": row.quote[:120],
                             "gold": q.get("gold_value")})
    print(f"example bank: {len(bank)}")
    model = _model("BAAI/bge-small-en-v1.5")
    bank_vec = model.encode([b["question"] for b in bank], normalize_embeddings=True,
                            convert_to_numpy=True)

    lines = ["# Few-shot examples (label-anchored)", "",
             f"Examples: {len(bank)} annotated questions; the three most similar are "
             "shown to the model with the row that answered them.", ""]
    for name, path in EVAL.items():
        questions = [q for q in load_jsonl(Path(path)) if q.get("gold_value") is not None]
        qvec = model.encode([q["question"] for q in questions],
                            normalize_embeddings=True, convert_to_numpy=True)

        def ask(i):
            sims = bank_vec @ qvec[i]
            top = np.argsort(-sims)[:3]
            examples = [{"question": bank[j]["question"], "row": bank[j]["row"]}
                        for j in top]
            result = run(questions[i]["question"], DeepSeekClient(), tools,
                         examples=examples)
            return score_answer(result, questions[i]["gold_value"], questions[i].get("acceptable_alternatives"))

        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(ask, range(len(questions))))
        counts = Counter(outcomes)
        n = len(outcomes)
        lines += [f"## {name} ({n} questions)", "",
                  "| correct | wrong | rejected | declined | accuracy |",
                  "|---|---|---|---|---|",
                  f"| {counts.get('correct',0)} | {counts.get('wrong',0)} | "
                  f"{counts.get('rejected',0)} | {counts.get('declined',0)} | "
                  f"{counts.get('correct',0)/n:.2f} |", ""]

    Path("reports/FEWSHOT.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
