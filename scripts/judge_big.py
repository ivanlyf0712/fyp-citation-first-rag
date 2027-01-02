#!/usr/bin/env python3
"""LLM judge over every system's answers; writes COMPARE_BIG.md."""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PROMPT = """You are grading an answer about a financial report.

Question: {question}
Reference value: {gold}
Answer: {answer}
Evidence the system cited:
{quotes}

Return ONLY JSON:
{{"correct": true/false, "faithful": true/false}}
"correct" means the answer's figure matches the reference value (rounding and
unit scaling allowed). "faithful" means every number in the answer appears in
the evidence above."""

NAMES = {"agent": "citation-first (ours)", "agent_nocheck": "agent, no verification",
         "chunk": "chunk RAG", "llamaindex": "LlamaIndex default RAG",
         "llama_citation": "LlamaIndex CitationQueryEngine", "clip": "CLIP page-image"}


def judge(item: dict) -> dict:
    key = os.environ["LITELLM_API_KEY"]
    base = os.environ["LITELLM_BASE_URL"].rstrip("/")
    resp = requests.post(f"{base}/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": "deepseek-chat", "temperature": 0, "max_tokens": 200,
              "messages": [{"role": "user", "content": PROMPT.format(
                  question=item["question"], gold=f"{item['gold']:,.2f}",
                  answer=(item.get("answer") or "")[:800],
                  quotes="\n".join(item.get("quotes") or [])[:1500] or "(none)")}]},
        timeout=90)
    resp.raise_for_status()
    text = resp.json()["choices"][0]["message"]["content"]
    start, end = text.find("{"), text.rfind("}")
    try:
        return json.loads(text[start:end + 1])
    except Exception:                                    # noqa: BLE001
        return {}


def kappa(a, b):
    n = len(a)
    if not n:
        return 0.0
    agree = sum(1 for x, y in zip(a, b) if x == y) / n
    pa = sum(1 for x in a if x) / n
    pb = sum(1 for x in b if x) / n
    expected = pa * pb + (1 - pa) * (1 - pb)
    return 0.0 if expected == 1 else (agree - expected) / (1 - expected)


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default="annotations/questions_bohai_65.jsonl")
    ap.add_argument("--pattern", default="compare_*.jsonl")
    ap.add_argument("--out", default="reports/COMPARE_BIG.md")
    args = ap.parse_args()
    questions = {}
    from finrag.real_eval import load_jsonl  # local import to keep path simple
    for q in load_jsonl(Path(args.questions)):
        questions[q["qid"]] = q
    lines = ["# Comparison on 65 questions with an LLM judge", "",
             "Bohai, 65 questions (22 label-derived, 14 concept, 29 paraphrase). "
             "Deterministic = first-number exact match with the gold; judge = "
             "`deepseek-chat` grading against the gold and the cited evidence.", "",
             "| system | n | deterministic correct | judge correct | judge faithful | "
             "agreement det–judge |", "|---|---|---|---|---|---|"]
    for path in sorted(Path("results").glob(args.pattern)):
        system = path.stem.replace("compare_", "").replace("_v2", "")
        rows = [json.loads(l) for l in path.read_text().splitlines()]
        for r in rows:
            q = questions.get(r["qid"], {})
            r["question"] = q.get("question", "")
            r["gold"] = q.get("gold_value", 0.0)
        with ThreadPoolExecutor(max_workers=8) as pool:
            verdicts = list(pool.map(judge, rows))
        det = [bool(r["correct"]) for r in rows]
        jc = [bool(v.get("correct")) for v in verdicts]
        jf = [bool(v.get("faithful")) for v in verdicts]
        n = len(rows)
        lines.append(f"| {NAMES.get(system, system)} | {n} | {sum(det)} | "
                     f"{sum(jc)} | {sum(jf)} | {kappa(det, jc):.2f} |")
    Path(args.out).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
