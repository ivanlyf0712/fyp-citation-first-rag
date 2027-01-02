#!/usr/bin/env python3
"""Head-to-head: the structured obligation judge on the metric-bench cases.

Reads results/obligation_bench_cases.jsonl (sufficient / wrong-metric easy /
wrong-metric hard) and asks the same structured judge used in
JUDGE_OBLIGATIONS.md whether the answer is admissible. Reports the judge's
inadmissible count next to the deterministic gate at L1+L2+L3 and +L4.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import verify_answer  # noqa: E402
from finrag.kg import KnowledgeGraph  # noqa: E402
from finrag.llm import DeepSeekClient, parse_turn  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from judge_obligations import PROMPT, evidence_text  # noqa: E402


def main() -> int:
    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    units = {u["unit_id"]: SimpleNamespace(**u) for u in raw}
    graph = KnowledgeGraph.build(list(units.values()))
    headers = {}
    for u in sorted(units.values(), key=lambda x: (-x.bbox[3], x.bbox[0])):
        if getattr(u, "source", "") == "docling-row":
            headers.setdefault((u.doc, u.page), u.quote)

    cases = load_jsonl(Path("results/obligation_bench_cases.jsonl"))

    def ask(case: dict) -> dict:
        prompt = PROMPT.format(
            question=case["question"], answer=case["answer"],
            evidence=evidence_text(case["citations"], units, headers))
        try:
            text, _usage = DeepSeekClient(max_tokens=350).complete(
                [{"role": "user", "content": prompt}])
            turn = parse_turn(text) or {}
            admissible = turn.get("admissible")
            if not isinstance(admissible, bool):
                admissible = None
            verdict = "parse_error" if admissible is None else str(admissible)
        except Exception as exc:                         # noqa: BLE001
            admissible, verdict = None, f"error: {exc}"[:120]
        l3 = verify_answer(case["answer"], case["citations"], units,
                           headers=headers, question=case["question"], graph=graph)
        l4 = verify_answer(case["answer"], case["citations"], units,
                           headers=headers, question=case["question"], graph=graph,
                           sufficiency=True)
        return {**case, "judge_admissible": admissible,
                "judge_verdict": verdict,
                "judge_inadmissible": admissible is False,
                "l3_admissible": l3["accepted"],
                "l4_admissible": l4["accepted"]}

    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(ask, cases))

    Path("results/obligation_bench_judge.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in rows) + "\n")

    tally = defaultdict(lambda: {"n": 0, "judge_inadmissible": 0,
                                 "parse_error": 0, "l3_admissible": 0,
                                 "l4_admissible": 0})
    for r in rows:
        t = tally[r["condition"]]
        t["n"] += 1
        t["judge_inadmissible"] += int(r["judge_inadmissible"])
        t["parse_error"] += int(r["judge_admissible"] is None)
        t["l3_admissible"] += int(r["l3_admissible"])
        t["l4_admissible"] += int(r["l4_admissible"])

    lines = ["# Metric-obligation bench — structured-judge baseline", "",
             "Same 190 cases as OBLIGATION_BENCH (sufficient, wrong-metric easy,",
             "wrong-metric hard). The judge is the structured `deepseek-chat`",
             "admission prompt from JUDGE_OBLIGATIONS (support / period / scope /",
             "metric; shown quotes, headers, locations; no gold).", "",
             "| condition | n | judge inadmissible | parse errors | det. admissible L1+L2+L3 | det. admissible +L4 |",
             "|---|---|---|---|---|---|"]
    for cond in ("sufficient", "wrong_metric_easy", "wrong_metric_hard"):
        t = tally[cond]
        if not t["n"]:
            continue
        lines.append(
            f"| {cond} | {t['n']} | {t['judge_inadmissible']} | {t['parse_error']} | "
            f"{t['l3_admissible']} | {t['l4_admissible']} |")
    lines += ["", "`sufficient` should be admissible; the wrong-metric conditions",
              "should be inadmissible. The judge sees exactly the evidence and the",
              "question, so this is the strong model baseline for the L4 metric rule.",
              "", "Note: the judge also sees the section/note location, so its scope",
              "verdict is a model-based scope check, not a deterministic one."]
    Path("reports/OBLIGATION_BENCH_JUDGE.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
