#!/usr/bin/env python3
"""Table + intervals + McNemar for the v2-bank comparison."""
from __future__ import annotations

import json
import random
from pathlib import Path

from scipy.stats import chi2


def boot(rows: list[bool]):
    random.seed(0)
    vals = []
    for _ in range(5000):
        sample = [random.choice(rows) for _ in rows]
        vals.append(sum(sample) / len(sample))
    vals.sort()
    return vals[int(0.025 * 5000)], vals[int(0.975 * 5000)]


def main() -> int:
    files = sorted(Path("results").glob("compare_*_v2.jsonl"))
    data = {}
    for f in files:
        name = f.stem.replace("compare_", "").replace("_v2", "")
        data[name] = {json.loads(l)["qid"]: json.loads(l)["correct"]
                      for l in f.read_text().splitlines()}
    names = [n for n in ("agent", "agent_nocheck", "chunk", "llamaindex",
                         "llama_citation", "clip") if n in data]
    lines = ["# Comparison on the v2 bank (65 questions, explicit period)", "",
             "Deterministic scoring; 95% bootstrap CI; McNemar vs the agent on the same items.",
             "", "| system | correct | 95% CI | McNemar p vs agent |", "|---|---|---|---|"]
    for name in names:
        rows = list(data[name].values())
        lo, hi = boot(rows)
        p = ""
        if name != "agent" and "agent" in data:
            b = sum(1 for q in data["agent"] if data["agent"][q] and not data[name].get(q))
            c = sum(1 for q in data["agent"] if not data["agent"][q] and data[name].get(q))
            stat = ((abs(b - c) - 1) ** 2 / (b + c)) if b + c else 0.0
            p = f"{float(chi2.sf(stat, 1)):.3f}" if b + c else "1.000"
        lines.append(f"| {name} | {sum(rows)}/{len(rows)} = {sum(rows)/len(rows):.2f} | "
                     f"[{lo:.2f}, {hi:.2f}] | {p} |")
    Path("reports/COMPARE_V2.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
