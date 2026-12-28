#!/usr/bin/env python3
"""Apply the sourced codebook rules to five flagged gold rows; write v4."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.real_eval import load_jsonl

RULES = {
    "C11": "Net loans and advances to customers",
    "PA08": "Net loans and advances to customers",
    "C12": "Deposits from customers",
    "PA09": "Deposits from customers",
    "PA02": "Interest expenses",
}


def main() -> int:
    units = [u for u in load_jsonl(Path("annotations/corpus/units.jsonl"))
             if u.get("source") == "docling-row"]
    rows = [json.loads(l) for l in
            Path("annotations/questions_bohai_65_v2.jsonl").read_text().splitlines()]
    out, changed = [], []
    for r in rows:
        label = RULES.get(r["qid"])
        if label:
            cands = [u for u in units
                     if u["quote"].split(" | ")[0].strip().lower() == label.lower()
                     and u.get("numbers")]
            if cands:
                # the row with the largest absolute value is the statement level
                best = max(cands, key=lambda u: abs(u["numbers"][0]))
                old = r["gold_value"]
                r = {**r, "gold_value": best["numbers"][0],
                     "required_units": [best["unit_id"]],
                     "codebook_rule": label, "gold_before_codebook": old}
                changed.append((r["qid"], old, best["numbers"][0]))
        out.append(r)
    Path("annotations/questions_bohai_65_v4.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in out) + "\n")
    for qid, old, new in changed:
        print(f"{qid}: {old:,} -> {new:,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
