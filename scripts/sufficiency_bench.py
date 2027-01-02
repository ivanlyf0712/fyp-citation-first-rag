#!/usr/bin/env python3
"""Paired sufficiency conditions: what does each level accept, and refuse?

For every annotated question with a right row (Bohai), build controlled cases:

  A sufficient      right value, right row
  B fabricated      a value absent from every quote
  C wrong year      the right row's other-year value (question names the year)
  D wrong scope     the same label in a segment/related-party note, answer
                    quotes *that* row's value

Each case is passed to the verifier at successively stronger levels (L1, +L2,
+L3, +L4). The table is the ladder in action: false acceptances per condition,
and whether the sufficient case still passes. L4's only measurement here is the
refusal cost (sufficient cases rejected); its incremental catch on a
missing-operand condition is not built yet.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import verify_answer  # noqa: E402
from finrag.kg import SEGMENT_HINTS, KnowledgeGraph  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402

YEAR = re.compile(r"\b(20\d{2})\b")


def main() -> int:
    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    units = {u["unit_id"]: SimpleNamespace(**u) for u in raw}
    graph = KnowledgeGraph.build(list(units.values()))
    headers = {}
    for u in sorted(units.values(), key=lambda x: (-x.bbox[3], x.bbox[0])):
        if getattr(u, "source", "") == "docling-row":
            headers.setdefault((u.doc, u.page), u.quote)

    by_label: dict[str, list] = defaultdict(list)
    for u in units.values():
        if getattr(u, "source", "") == "docling-row":
            by_label[u.quote.split(" | ")[0].strip().lower()].append(u)

    questions = []
    for name in ("questions.jsonl", "questions_blind.jsonl",
                 "questions_paraphrase2.jsonl", "questions_paraphrase3.jsonl"):
        for q in load_jsonl(Path("annotations") / name):
            if q.get("required_units") and q.get("gold_value") is not None:
                questions.append(q)
    questions = questions[:80]

    conditions = ["sufficient", "fabricated", "wrong_year", "wrong_scope"]
    levels = [("L1", False, False), ("L1+L2", True, False),
              ("L1+L2+L3", True, True), ("+L4", True, True)]
    tally = {c: {name: [0, 0] for name, _a, _b in levels} for c in conditions}
    skipped = 0

    for q in questions:
        row = units.get(q["required_units"][0])
        if row is None:
            continue
        qtext = q["question"]
        gold = q["gold_value"]
        years = YEAR.findall(qtext)

        # questions that name a year must have the gold in that year's column;
        # the label-derived set has nine "compared with 2023" questions that
        # inherit the 2024 value — ambiguous, so they are recorded and skipped
        if years:
            head = headers.get((row.doc, row.page), "")
            head_cells = [c.strip() for c in head.split("|")]
            idx = next((i for i, c in enumerate(head_cells) if years[0] in c), None)
            row_cells = [c.strip() for c in row.quote.split("|")]
            if idx is not None and idx + 1 < len(row_cells):
                from finrag.ingest import parse_numbers
                vals, _ = parse_numbers(row_cells[idx + 1])
                if vals and abs(vals[0] - gold) > 1e-6 * max(1.0, abs(gold)):
                    skipped += 1
                    continue

        gold_text = f"{gold:,.4f}".rstrip("0").rstrip(".")
        cases = [("sufficient", gold_text, row)]
        cases.append(("fabricated", "7,777,777", row))
        if years:
            head = headers.get((row.doc, row.page), "")
            head_cells = [c.strip() for c in head.split("|")]
            asked = next((i for i, c in enumerate(head_cells) if years[0] in c), None)
            row_cells = [c.strip() for c in row.quote.split("|")]
            if asked is not None and len(row_cells) > asked + 1:
                from finrag.ingest import parse_numbers
                for i, cell in enumerate(row_cells[asked + 1:], start=asked + 1):
                    vals, _ = parse_numbers(cell)
                    if vals and abs(vals[0] - gold) > 1e-6 * max(1.0, abs(gold)):
                        cases.append(("wrong_year", f"{abs(vals[0]):,.4f}", row))
                        break
        # wrong scope: same label elsewhere with a different first number
        for twin in by_label.get(row.quote.split(" | ")[0].strip().lower(), []):
            if twin.unit_id == row.unit_id or not twin.numbers:
                continue
            section = (getattr(twin, "note_topic", "") + " " +
                       getattr(twin, "context", "")).lower()
            if any(h in section for h in SEGMENT_HINTS) and twin.numbers[0] != gold:
                cases.append(("wrong_scope", f"{abs(twin.numbers[0]):,.4f}", twin))
                break
        for condition, value, cited in cases:
            for name, l2, l3 in levels:
                r = verify_answer(f"The figure was {value}.", [cited.unit_id], units,
                                  headers=headers if l2 else None,
                                  question=qtext, graph=graph if l3 else None,
                                  sufficiency=(name == "+L4"))
                accepted = r["accepted"]
                tally[condition][name][0] += int(accepted)
                tally[condition][name][1] += 1

    lines = ["# Sufficiency benchmark — acceptance by condition and level", "",
             "Cases built from real Bohai rows; numbers in cells are accepted/total.", "",
             "| condition | " + " | ".join(n for n, _a, _b in levels) + " |",
             "|---|" + "---|" * len(levels)]
    for c in conditions:
        cells = []
        for name, _a, _b in levels:
            acc, tot = tally[c][name]
            cells.append(f"{acc}/{tot}" if tot else "—")
        lines.append(f"| {c} | " + " | ".join(cells) + " |")
    lines += ["", f"Questions skipped as ambiguous (year named, gold from another "
              f"column): {skipped}.", "",
              "`sufficient` must stay accepted; every other condition should fall to 0 "
              "as levels are added. L1 = support, L2 = year column, L3 = scope graph, "
              "L4 = obligation check."]
    Path("reports/SUFFICIENCY_BENCH.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
