#!/usr/bin/env python3
"""Two model-verifier baselines on the same paired cases as the deterministic gate.

  claim_support  FinGround-style: decompose the answer into atomic claims and
                 check each against the cited evidence (claim support only —
                 does not judge whether the evidence answers the question).
  jev_style      Same-Number/Jev-style source support: does the cited evidence
                 support the answer for the quantity requested in the question
                 (value, period, entity/role, sign, unit)?

Both are prompt approximations of the published systems, not their code. The
structured obligation judge (JUDGE_OBLIGATIONS / OBLIGATION_BENCH_JUDGE) is
shown in the same table for reference.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import verify_answer  # noqa: E402
from finrag.llm import DeepSeekClient, parse_turn  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from judge_obligations import build_cases, evidence_text  # noqa: E402

CLAIM_SUPPORT = """You are a financial claim verifier. A model wrote the answer below to a question about a financial report.

Question: {question}
Answer: {answer}

Cited evidence:
{evidence}

Decompose the answer into atomic claims. For each claim decide whether it is
supported by the cited evidence: for a numerical claim check the value (allow
rounding and unit scaling), and the period and entity/accounting role as the
claim states them. Judge claim support only; do not decide whether the answer
chose the best evidence or whether the evidence answers the question.

Return ONLY JSON:
{{"claims": [{{"claim": "...", "verdict": "supported|contradicted|unverifiable"}}],
 "admissible": true/false, "reason": "short"}}
Admit only if every claim is supported."""

JEV_STYLE = """You are a source-support verifier. Does the cited evidence support the answer's numerical claim for the quantity requested in the question?

Question: {question}
Answer: {answer}

Cited evidence:
{evidence}

Check the value, period, entity/cohort/accounting role, sign and unit. Allow
harmless paraphrase and rounding; reject if the cited evidence is a different
period, a different scope or a different metric than the question asks.

Return ONLY JSON: {{"admissible": true/false, "reason": "short"}}"""


def main() -> int:
    ladder, units, headers, graph = build_cases()
    metric = load_jsonl(Path("results/obligation_bench_cases.jsonl"))
    cases = [dict(c, bench="ladder") for c in ladder] + \
            [dict(c, bench="metric") for c in metric]

    def ask(case: dict) -> dict:
        evidence = evidence_text(case["citations"], units, headers)
        out = dict(case)
        for name, prompt in (("claim_support", CLAIM_SUPPORT),
                             ("jev_style", JEV_STYLE)):
            try:
                text, _usage = DeepSeekClient(max_tokens=450).complete(
                    [{"role": "user", "content": prompt.format(
                        question=case["question"], answer=case["answer"],
                        evidence=evidence)}])
                turn = parse_turn(text) or {}
                value = turn.get("admissible")
                out[name] = value if isinstance(value, bool) else None
            except Exception:                           # noqa: BLE001
                out[name] = None
        det = verify_answer(case["answer"], case["citations"], units,
                            headers=headers, question=case["question"],
                            graph=graph)
        out["det_l3_admissible"] = det["accepted"]
        det4 = verify_answer(case["answer"], case["citations"], units,
                             headers=headers, question=case["question"],
                             graph=graph, sufficiency=True)
        out["det_l4_admissible"] = det4["accepted"]
        return out

    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(ask, cases))

    # structured-judge reference rows
    judge175 = {(r["qid"], r["condition"], r["question"], r["answer"]):
                bool((r.get("judge") or {}).get("admissible"))
                for r in load_jsonl(Path("results/judge_obligations.jsonl"))}
    judge190 = {(r["qid"], r["condition"], r["question"], r["answer"]):
                r.get("judge_admissible")
                for r in load_jsonl(Path("results/obligation_bench_judge.jsonl"))}
    for r in rows:
        key = (r["qid"], r["condition"], r["question"], r["answer"])
        ref = judge175.get(key) if r["bench"] == "ladder" else judge190.get(key)
        r["structured_judge_admissible"] = ref

    Path("results/model_verifier_bench.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in rows) + "\n")

    def tally(bench: str) -> list[tuple[str, dict]]:
        conds = ("sufficient", "fabricated", "wrong_year", "wrong_scope") \
            if bench == "ladder" else \
            ("sufficient", "wrong_metric_easy", "wrong_metric_hard")
        out = []
        for cond in conds:
            group = [r for r in rows if r["bench"] == bench and r["condition"] == cond]
            if not group:
                continue
            t = {"n": len(group)}
            for name in ("claim_support", "jev_style",
                         "structured_judge_admissible", "det_l3_admissible",
                         "det_l4_admissible"):
                vals = [r.get(name) for r in group]
                t[name] = {
                    "rejected": sum(1 for v in vals if v is False),
                    "missing": sum(1 for v in vals if v is None),
                } if name in ("claim_support", "jev_style", "structured_judge_admissible") \
                    else sum(1 for v in vals if v is False)
            out.append((cond, t))
        return out

    lines = ["# Model-verifier baselines on the paired cases (3 January 2027)", "",
             "Prompt approximations, not the published code: `claim_support` is a",
             "FinGround-style claim-support verifier; `jev_style` a Same-Number/Jev-style",
             "question-aware source-support verifier. Both use `deepseek-chat`, temperature 0.",
             "The structured obligation judge is the prompt from JUDGE_OBLIGATIONS.",
             "Counts are *rejected*; `sufficient` should be accepted, every other",
             "condition rejected.", ""]
    for bench, title in (("ladder", "175-case ladder bench"), ("metric", "190-case metric bench")):
        lines += [f"## {title}", "",
                  "| condition | n | claim_support | jev_style | structured judge | det L3 | det L4 |",
                  "|---|---|---|---|---|---|---|"]
        for cond, t in tally(bench):
            cells = []
            for name in ("claim_support", "jev_style", "structured_judge_admissible"):
                cells.append(f"{t[name]['rejected']}/{t['n']}"
                             + (f" (+{t[name]['missing']} missing)" if t[name]["missing"] else ""))
            lines.append(f"| {cond} | {t['n']} | " + " | ".join(cells)
                         + f" | {t['det_l3_admissible']}/{t['n']} | {t['det_l4_admissible']}/{t['n']} |")
        lines.append("")
    lines += ["`claim_support` judges whether the claims are supported by the cited",
              "evidence, not whether the evidence answers the question — the",
              "FinGround-style baseline. `jev_style` is question-aware. The",
              "deterministic rows are the gate at L1+L2+L3 and +L4.",
              "The same cases can be read as false admission (1 - rejected/n) and",
              "refusal of sufficient evidence (rejected on the sufficient rows)."]
    Path("reports/MODEL_VERIFIER_BENCH.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
