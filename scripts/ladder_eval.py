#!/usr/bin/env python3
"""The verification ladder on controlled cases: what each level catches.

Cases are real units from the Bohai filing. Each is labelled with the level it
should fail. L1 = support, L2 = year column, L3 = scope, L4 = sufficiency.

    python scripts/ladder_eval.py
"""
from __future__ import annotations

import pathlib
import sys
from types import SimpleNamespace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from finrag.agent_rag import verify_answer  # noqa: E402
from finrag.kg import KnowledgeGraph  # noqa: E402
from finrag.obligations import sufficiency_problems  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402


def main() -> int:
    raw = attach_sections(load_jsonl(pathlib.Path("annotations/corpus/units.jsonl")))
    units = {u["unit_id"]: SimpleNamespace(**u) for u in raw}
    graph = KnowledgeGraph.build(list(units.values()))
    headers = {}
    for u in sorted(units.values(), key=lambda x: (-x.bbox[3], x.bbox[0])):
        if getattr(u, "source", "") == "docling-row":
            headers.setdefault((u.doc, u.page), u.quote)

    def find(prefix, page=None):
        for u in units.values():
            if u.quote.startswith(prefix) and (page is None or u.page == page):
                return u
        raise KeyError(prefix)

    net24 = find("Net profit | 5,255,815", page=18)
    op18 = find("Operating expenses | (10,488,740)", page=18)
    op222 = find("Operating expenses | 26,325", page=222)
    tax = find("Income tax expense | (77,215)", page=18)
    pbt = find("Profit before taxation | 5,333,030", page=18)

    def check(question, answer, cites, l4=False):
        result = verify_answer(answer, [c.unit_id for c in cites], units,
                               headers=headers, question=question, graph=graph,
                               sufficiency=l4)
        return result["status"], result["failures"]

    cases = [
        ("support · wrong number", "What was the net profit in 2024?",
         "Net profit was 9,999,999 thousand.", [net24], False),
        ("support · correct", "What was the net profit in 2024?",
         "Net profit was 5,255,815 thousand.", [net24], False),
        ("column · prior-year value", "What was the net profit in 2024?",
         "Net profit was 5,080,903 thousand.", [net24], False),
        ("column · right year", "What was the net profit in 2023?",
         "Net profit was 5,080,903 thousand.", [net24], False),
        ("scope · related-party note", "What were the Group's operating expenses in 2024?",
         "Operating expenses were 26,325 thousand.", [op222], False),
        ("scope · primary statement", "What were the Group's operating expenses in 2024?",
         "Operating expenses were 10,488,740 thousand.", [op18], False),
        ("scope · question is about related parties",
         "How much operating expense was paid to related parties?",
         "Operating expenses were 26,325 thousand.", [op222], False),
    ]
    lines = ["# The verification ladder", "",
             "| case | verdict | first failure |", "|---|---|---|"]
    for name, q, a, cites, l4 in cases:
        status, failures = check(q, a, cites, l4)
        lines.append(f"| {name} | {status} | {failures[0][:80] if failures else '—'} |")

    # L4 cases: obligation coverage for a computed ratio (no single quote holds it)
    ratio_q = "What was the implied tax rate on the Group's profit?"
    lines += ["", "## Level 4 — obligation coverage (a ratio no single quote holds)", "",
              "| cited evidence | obligation problems |", "|---|---|"]
    for label, cites in (("income tax row only", [tax]),
                         ("income tax row + profit before taxation row", [tax, pbt])):
        problems = sufficiency_problems(ratio_q,
                                        [units[c.unit_id] for c in cites],
                                        headers, numbers=[0.0145])
        lines.append(f"| {label} | {problems[0][:90] if problems else 'none — evidence complete'} |")

    pathlib.Path("reports/LADDER.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
