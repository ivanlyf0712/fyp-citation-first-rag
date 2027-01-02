#!/usr/bin/env python3
"""Metric obligation bench: right value, right year, right scope, wrong metric.

Constructs paired cases where the answer's number is in the cited row, in the
asked year's column, and the row is in the question's scope — so L1, L2 and L3
all pass — but the cited metric is not the metric the question names. The L4
metric obligation (question words vs cited quote) is supposed to catch these.
Two distractor types isolate it:
  easy  the cited quote shares no content word with the question;
  hard  the quote shares at least one content word ("net", "income", ...), so a
        lexical metric check should miss it.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import verify_answer  # noqa: E402
from finrag.ingest import parse_numbers  # noqa: E402
from finrag.kg import KnowledgeGraph  # noqa: E402
from finrag.obligations import content_words  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.verify import YEAR_IN_QUESTION, column_map  # noqa: E402


def fmt(value: float) -> str:
    return f"{value:,.4f}".rstrip("0").rstrip(".")


def main() -> int:
    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    units = {u["unit_id"]: SimpleNamespace(**u) for u in raw}
    graph = KnowledgeGraph.build(list(units.values()))
    rows = [u for u in units.values() if getattr(u, "source", "") == "docling-row"]
    headers = {}
    for u in sorted(rows, key=lambda x: (-x.bbox[3], x.bbox[0])):
        headers.setdefault((u.doc, u.page), u.quote)
    questions = load_jsonl(Path("annotations/questions_bohai_65_v6.jsonl"))

    levels = [("L1", False, False), ("L1+L2", True, False),
              ("L1+L2+L3", True, True), ("+L4", True, True)]
    conditions = ("sufficient", "wrong_metric_easy", "wrong_metric_hard")
    tally = {c: {n: [0, 0] for n, _a, _b in levels} for c in conditions}
    missing = defaultdict(int)
    case_rows: list[dict] = []

    def value_in_year(row, year):
        mapping = column_map(headers.get((row.doc, row.page), ""), row.quote)
        if not mapping or not row.quote or not year:
            return None
        cells = [c.strip() for c in row.quote.split("|")]
        for y, index in mapping:
            if y == year and index < len(cells):
                vals, _flag = parse_numbers(cells[index])
                if vals:
                    return vals[0]
        return None

    for q in questions:
        row = units.get(q["required_units"][0]) if q.get("required_units") else None
        if row is None or q.get("gold_value") is None:
            continue
        qtext = q["question"]
        gold = float(q["gold_value"])
        years = YEAR_IN_QUESTION.findall(qtext)
        year = years[0] if years else None
        qwords = set(content_words(qtext))

        def levels_for(cited_id: str, value: float):
            answer = f"The figure was {fmt(value)}."
            out = {}
            for name, use_l2, use_l3 in levels:
                r = verify_answer(answer, [cited_id], units,
                                  headers=headers if use_l2 else None,
                                  question=qtext,
                                  graph=graph if use_l3 else None,
                                  sufficiency=(name == "+L4"))
                out[name] = bool(r["accepted"])
            return out

        res = levels_for(row.unit_id, gold)
        for name, _a, _b in levels:
            tally["sufficient"][name][0] += int(res[name])
            tally["sufficient"][name][1] += 1
        case_rows.append({"qid": q["qid"], "condition": "sufficient",
                          "question": qtext, "answer": f"The figure was {fmt(gold)}.",
                          "citations": [row.unit_id]})

        found = {"easy": None, "hard": None}
        for cand in rows:
            if cand.unit_id == row.unit_id or not cand.numbers:
                continue
            label = cand.quote.split(" | ")[0].strip()
            if not re.search(r"[A-Za-z]", label):
                continue                               # header / year row, not a metric
            if cand.quote == headers.get((cand.doc, cand.page)):
                continue
            value = value_in_year(cand, year) if year else cand.numbers[0]
            if value is None or abs(value - gold) <= 1e-6 * max(1.0, abs(gold)):
                continue
            if 1900 <= abs(value) <= 2100:
                continue                               # year-like numbers get stripped
            if graph.scope_problems(qtext, [cand.unit_id]):
                continue
            overlap = qwords & set(re.findall(r"[a-z]{3,}", cand.quote.lower()))
            kind = "easy" if not overlap else "hard"
            if found[kind] is None:
                found[kind] = (cand, value)
            if found["easy"] and found["hard"]:
                break
        for kind, pair in found.items():
            cond = f"wrong_metric_{kind}"
            if pair is None:
                missing[cond] += 1
                continue
            cand, value = pair
            res = levels_for(cand.unit_id, value)
            for name, _a, _b in levels:
                tally[cond][name][0] += int(res[name])
                tally[cond][name][1] += 1
            case_rows.append({"qid": q["qid"], "condition": cond,
                              "question": qtext,
                              "answer": f"The figure was {fmt(value)}.",
                              "citations": [cand.unit_id]})

    lines = ["# Metric-obligation bench (2 January 2027)", "",
             "Right value, right year, right scope, **wrong metric**. Cases are built",
             "from the v6 bank and the Bohai rows; each row cites a real row whose",
             "value it carries, so L1–L3 can pass; only the metric obligation (L4",
             "question-word overlap) can reject it.", "",
             "| condition | " + " | ".join(n for n, _a, _b in levels) + " |",
             "|---|" + "---|" * len(levels)]
    for c in conditions:
        cells = []
        for name, _a, _b in levels:
            acc, tot = tally[c][name]
            cells.append(f"{acc}/{tot}" if tot else "—")
        lines.append(f"| {c} | " + " | ".join(cells) + " |")
    lines += ["", f"Questions with no distractor of a kind: easy {missing['wrong_metric_easy']}, "
              f"hard {missing['wrong_metric_hard']}.", "",
              "`sufficient` must stay accepted; both wrong-metric conditions should fall",
              "to 0 at +L4 if the metric obligation works. `hard` shares words such as",
              "net/income with the question, so a lexical check is expected to miss some."]
    Path("reports/OBLIGATION_BENCH.md").write_text("\n".join(lines) + "\n")
    Path("results/obligation_bench_cases.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in case_rows) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
