#!/usr/bin/env python3
"""Mechanical cleanup of the 65-question bank (no human needed).

- Questions that name no period get "in 2024" appended (the gold is the current
  year column; this states the intended period explicitly).
- Items the auditor flagged as measure/scope-ambiguous are kept but marked
  `clean=false` so accuracy can be reported on the clean subset as well.
- Items whose question wording contradicts the gold row label are marked
  `gold_suspect` for the human queue.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

AUDIT = Path("annotations/questions_bohai_65_audit.jsonl")
OUT = Path("annotations/questions_bohai_65_v2.jsonl")


def main() -> int:
    rows = [json.loads(l) for l in AUDIT.read_text().splitlines()]
    out = []
    for r in rows:
        q = r["question"].strip()
        new_q = q
        if not r["local"].get("year_named"):
            new_q = re.sub(r"\?\s*$", "", q) + " in 2024?"
        problems = r["verdict"].get("problems", [])
        label = (r.get("label") or "").lower()
        gold_suspect = False
        if "after provisions" in q.lower() and "gross" in label:
            gold_suspect = True
        if "pay for" in q.lower() and "changes in" in label:
            gold_suspect = True
        clean = not any(p in ("ambiguous_measure", "ambiguous_scope") for p in problems)
        out.append({**{k: r[k] for k in ("qid", "gold_value", "required_units", "set")},
                    "question": new_q, "original_question": q,
                    "clean": clean, "gold_suspect": gold_suspect,
                    "problems": problems,
                    "alternatives": r["verdict"].get("acceptable_alternatives", []),
                    "suggested_rewrite": r["verdict"].get("suggested_rewrite", "")})
    OUT.write_text("\n".join(json.dumps(r, sort_keys=True) for r in out) + "\n")
    clean = [r for r in out if r["clean"]]
    print(f"{len(out)} items; clean {len(clean)}; gold_suspect "
          f"{sum(r['gold_suspect'] for r in out)}; questions rewritten "
          f"{sum(r['question'] != r['original_question'] for r in out)}")
    from collections import Counter
    print("clean per set:", Counter(r["set"] for r in clean))
    Path("annotations/questions_bohai_clean.jsonl").write_text(
        "\n".join(json.dumps({k: r[k] for k in ("qid", "question", "gold_value",
                                                "required_units", "set")},
                             sort_keys=True) for r in clean) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
