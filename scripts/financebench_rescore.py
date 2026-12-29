#!/usr/bin/env python3
"""Re-interpret the cached FinanceBench run on its numeric subset.

The first FinanceBench run scored 94 items. Only 38 of them have a numeric gold
answer: the old helper took the first number anywhere in a prose answer, so
qualitative items were scored too. This script restores the shown/withheld
split for that run using its stored outcomes. It does not call the model.

The cached answer text was truncated to 200 characters by the first run, so a
re-score with the fixed parser is not valid from this file; the evaluator was
fixed to store full answers. A rerun is the final number.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.financebench import OUTCOMES, numeric_gold  # noqa: E402

RAW = Path("annotations/external/financebench.jsonl")
CACHE = Path("results/financebench_eval.jsonl")


def old_outcome(row: dict) -> str:
    """The stored outcome with the shown/withheld distinction restored."""
    outcome = row.get("outcome", "")
    if outcome == "wrong":
        return ("wrong_admitted" if row.get("verification") == "accepted"
                else "wrong_withheld")
    return outcome


def counts(rows: list[dict], field: str) -> Counter:
    return Counter(row[field] for row in rows)


def main() -> int:
    raw = [json.loads(line) for line in RAW.read_text().splitlines() if line.strip()]
    cached = [json.loads(line) for line in CACHE.read_text().splitlines()
              if line.strip()]
    gold = {r["financebench_id"]: numeric_gold(r["answer"]) for r in raw}
    numeric_total = sum(1 for value in gold.values() if value is not None)

    rows = []
    for row in cached:
        value = gold.get(row["id"])
        if value is None:
            continue
        rows.append({
            "id": row["id"], "doc": row.get("doc", ""), "gold": value,
            "question_type": row.get("question_type", ""),
            "outcome": old_outcome(row),
            "verification": row.get("verification", ""),
            "answer_prefix": (row.get("answer") or row.get("draft") or "")[:200],
        })

    old_counts = counts(rows, "outcome")
    excluded = len(cached) - len(rows)

    lines = ["# FinanceBench scoring audit — numeric subset (30 Dec 2026)", "",
             f"The open set has {numeric_total} numeric-gold questions; "
             f"{len(rows)} of them have a parsed document and cached answer. "
             f"The other {excluded} of the {len(cached)} cached "
             "items were qualitative answers that merely mentioned a number "
             "(the old helper took the first number anywhere in the prose). "
             f"Those {excluded} items are excluded; the old 94-item table was not a "
             "numeric-QA result.", "",
             "The cached run is re-read here with the shown/withheld split "
             "restored. These are the same scores the old run produced for its "
             "numeric items; no new model answers are involved.", "",
             "| outcome | numeric 38 |", "|---|---|"]
    for key in OUTCOMES:
        lines.append(f"| {key} | {old_counts.get(key, 0)} |")
    lines += ["", "For comparison, the old 94-item table (18 correct, 20 "
              "withheld_correct, 49 wrong, 7 declined) mixed 56 qualitative "
              "answers into the numeric count. It must not be quoted as a "
              "numeric-QA result.", "",
              "The parser fix matters for US filings: `$2,018 million` used to "
              "be deleted as the year 2018 (for example "
              "`financebench_id_01928`, whose gold is $2,018mn). 0.1% is the "
              "main-bank tolerance; FinanceBench golds are rounded (e.g. "
              "`$8.70` vs `8.738`), so report any tolerance change explicitly.", ""]

    lines += ["", "## Status", "",
              "The cached answer text is a 200-character prefix, so it cannot "
              "be re-scored with the fixed parser without losing numbers after "
              "the prefix. The evaluator now stores full answers and applies "
              "the numeric-gold filter; rerun `scripts/financebench_eval.py` "
              "with the API key for the final external number.", ""]

    Path("reports/FINANCEBENCH_RESCORE.md").write_text("\n".join(lines) + "\n")
    Path("results/financebench_rescore.jsonl").write_text(
        "\n".join(json.dumps(row, sort_keys=True) for row in rows) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
