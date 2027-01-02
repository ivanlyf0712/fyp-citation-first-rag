#!/usr/bin/env python3
"""Per-set accuracy with bootstrap CIs; McNemar tests against baselines."""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.real_eval import load_jsonl  # noqa: E402


def boot(rows, fn, n=5000):
    random.seed(0)
    vals = []
    for _ in range(n):
        sample = [random.choice(rows) for _ in rows]
        vals.append(fn(sample))
    vals.sort()
    return vals[int(0.025 * n)], vals[int(0.975 * n)]


def main() -> int:
    from scipy.stats import chi2
    qs = {q["qid"]: q for q in load_jsonl(
        Path("annotations/questions_bohai_65.jsonl"))}
    systems = {}
    for path in sorted(Path("results").glob("compare_*.jsonl")):
        name = path.stem.replace("compare_", "")
        systems[name] = {json.loads(l)["qid"]: json.loads(l)["correct"]
                         for l in path.read_text().splitlines()}

    lines = ["# Statistical view of the 65-question comparison", "",
             "Deterministic correctness; 95% bootstrap CI (5,000 resamples).", "",
             "| system | overall | 95% CI |", "|---|---|---|"]
    for name in ("agent", "agent_nocheck", "chunk", "llamaindex",
                 "llama_citation", "clip"):
        if name not in systems:
            continue
        rows = [bool(v) for v in systems[name].values()]
        n = len(rows)
        lo, hi = boot(rows, lambda s: sum(s) / len(s))
        lines.append(f"| {name} | {sum(rows)}/{n} = {sum(rows)/n:.2f} | "
                     f"[{lo:.2f}, {hi:.2f}] |")
    lines += ["", "Per-set accuracy (agent):", "",
              "| set | n | correct |", "|---|---|---|"]
    for tag in ("L", "C", "PA", "PB"):
        rows = [bool(systems["agent"][q]) for q in systems["agent"] if qs[q]["set"] == tag]
        lines.append(f"| {tag} | {len(rows)} | {sum(rows)}/{len(rows)} |")
    lines += ["", "McNemar, agent vs baseline (paired on the same 65 items):", "",
              "| baseline | agent only | baseline only | p |", "|---|---|---|---|"]
    for name in ("agent_nocheck", "chunk", "llamaindex", "llama_citation", "clip"):
        if name not in systems:
            continue
        b = sum(1 for q in systems["agent"]
                if systems["agent"][q] and not systems[name][q])
        c = sum(1 for q in systems["agent"]
                if not systems["agent"][q] and systems[name][q])
        if b + c == 0:
            p = 1.0
        else:
            stat = (abs(b - c) - 1) ** 2 / (b + c)
            p = float(chi2.sf(stat, 1))
        lines.append(f"| {name} | {b} | {c} | {p:.3f} |")
    Path("reports/COMPARE_STATS.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
