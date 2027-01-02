#!/usr/bin/env python3
"""Structured judge on the natural 65 answers (secondary case set)."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge_obligations import PROMPT, evidence_text  # noqa: E402


def main() -> int:
    units = {u["unit_id"]: SimpleNamespace(**u) for u in
             attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))}
    objects = list(units.values())
    headers = {}
    for u in sorted(objects, key=lambda x: (-x.bbox[3], x.bbox[0])):
        if getattr(u, "source", "") == "docling-row":
            headers.setdefault((u.doc, u.page), u.quote)
    questions = {q["qid"]: q for q in load_jsonl(
        Path("annotations/questions_bohai_65.jsonl"))}

    # map a saved quote back to its unit (prefix match)
    def lookup(quote: str):
        prefix = quote[:120]
        for u in objects:
            if u.quote.startswith(prefix):
                return u.unit_id
        return None

    rows = [json.loads(l) for l in Path("results/compare_agent.jsonl").read_text().splitlines()]
    out = []
    for r in rows:
        q = questions[r["qid"]]
        cites = [c for c in (lookup(x) for x in r["quotes"]) if c]
        evidence = evidence_text(cites, units, headers) if cites else (
            "\n\n".join(f'Quote: "{x[:300]}"' for x in r["quotes"]) or "(none)")
        text, _u = DeepSeekClient(max_tokens=500).complete(
            [{"role": "user", "content": PROMPT.format(
                question=q["question"], answer=r["answer"], evidence=evidence)}])
        a, b = text.find("{"), text.rfind("}")
        try:
            verdict = json.loads(text[a:b + 1])
        except Exception:                                # noqa: BLE001
            verdict = {}
        out.append({**r, "judge": verdict})

    Path("results/judge_natural.jsonl").write_text(
        "\n".join(json.dumps(x) for x in out) + "\n")
    cross = Counter((bool(r["correct"]), bool(r["judge"].get("admissible")))
                    for r in out)
    lines = ["# Structured judge on the natural 65 answers", "",
             "Rows: (deterministic correctness, judge admissibility).", "",
             "| | judge admissible | judge inadmissible |", "|---|---|---|",
             f"| correct answer | {cross[(True, True)]} | {cross[(True, False)]} |",
             f"| wrong answer | {cross[(False, True)]} | {cross[(False, False)]} |",
             "", f"n = {len(out)}"]
    Path("reports/NATURAL_JUDGE.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
