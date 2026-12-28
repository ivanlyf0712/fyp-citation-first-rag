#!/usr/bin/env python3
"""Generate casual rewordings of the label questions for selection training."""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.llm import DeepSeekClient, parse_turn  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402

PROMPT = """Reword this question in three different casual ways a colleague might
ask it. Keep what is being asked (and the year, if any). Do not use the original
wording. Reply with JSON only: {{"paraphrases": ["...", "...", "..."]}}

Question: {question}"""


def main() -> int:
    sources = [Path("annotations/questions_bohai_65.jsonl"),
               Path("annotations/questions_corpus_auto.jsonl")]
    questions = []
    for path in sources:
        for q in load_jsonl(path):
            if q.get("required_units") and q.get("gold_value") is not None:
                questions.append(q)
    print(f"{len(questions)} base questions", flush=True)

    def one(q):
        try:
            text, _u = DeepSeekClient(max_tokens=200).complete(
                [{"role": "user", "content": PROMPT.format(question=q["question"])}])
            turn = parse_turn(text) or {}
            paras = [str(x).strip() for x in turn.get("paraphrases", []) if str(x).strip()]
        except Exception:                                # noqa: BLE001
            paras = []
        return {"qid": q["qid"], "question": q["question"], "paraphrases": paras,
                "gold_value": q["gold_value"], "required_units": q["required_units"],
                "doc": q.get("doc", "")}

    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(one, questions))
    Path("annotations/paraphrase_train.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in rows) + "\n")
    have = sum(1 for r in rows if r["paraphrases"])
    print(f"{have}/{len(rows)} have paraphrases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
