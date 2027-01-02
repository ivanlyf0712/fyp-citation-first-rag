#!/usr/bin/env python3
"""The primary instrument: a structured obligation judge over the paired cases.

For every controlled case (sufficient / fabricated / wrong-year / wrong-scope)
the judge is shown the question, the answer, the cited quotes, each quote's
column header and its statement/note location. It returns pass/fail for each
obligation and an overall admissibility verdict. Scored against the construction
label; the deterministic checks are reported beside it for comparison.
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
from finrag.kg import KnowledgeGraph, SEGMENT_HINTS  # noqa: E402
from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402

YEAR = re.compile(r"\b(20\d{2})\b")
SETS = ["annotations/questions.jsonl", "annotations/questions_blind.jsonl",
        "annotations/questions_paraphrase2.jsonl", "annotations/questions_paraphrase3.jsonl"]
PROMPT = """You are auditing an answer about a financial report.

Question: {question}
Answer: {answer}

Cited evidence:
{evidence}

Audit conventions:
- If the question names no period, treat the current reporting period (the
  first numeric column of the header) as the intended period; an answer quoting
  that column passes the period obligation.
- Treat different wordings for the same reported line item as a match (e.g.
  "provision coverage ratio" and "Allowance coverage ratio"); mark metric fail
  only when the row names a different concept.

The answer must satisfy these obligations:
- support: every number in the answer appears in a cited quote (allowing rounding
  and unit scaling);
- period: the cited column matches the period the question asks about;
- scope: the cited row belongs to the statement/note scope the question asks
  about (for a Group/Bank/total question, not a segment or related-party note);
- metric: the cited row's label names the thing the question asks about.

Return ONLY a JSON object with one key per obligation ("pass", "fail" or
"unclear"), an overall "admissible" true/false, and a short reason:
{{"support": "...", "period": "...", "scope": "...", "metric": "...",
 "admissible": true, "reason": "..."}}"""


def evidence_text(citations, units, headers):
    blocks = []
    for uid in citations:
        u = units.get(uid)
        if u is None:
            continue
        head = headers.get((u.doc, u.page), "")
        loc = " / ".join(x for x in (getattr(u, "section", ""),
                                     getattr(u, "note_topic", ""),
                                     getattr(u, "context", "")) if x)
        blocks.append(f'Quote: "{u.quote[:300]}"\nHeader: {head or "(none)"}\n'
                      f"Location: {loc or '(unknown)'}")
    return "\n\n".join(blocks) or "(none)"


def build_cases():
    """Build the 175 paired cases (sufficient / fabricated / wrong-year / wrong-scope)."""
    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    units = {u["unit_id"]: SimpleNamespace(**u) for u in raw}
    objects = list(units.values())
    graph = KnowledgeGraph.build(objects)
    headers = {}
    for u in sorted(objects, key=lambda x: (-x.bbox[3], x.bbox[0])):
        if getattr(u, "source", "") == "docling-row":
            headers.setdefault((u.doc, u.page), u.quote)

    by_label: dict[str, list] = defaultdict(list)
    for u in objects:
        if getattr(u, "source", "") == "docling-row":
            by_label[u.quote.split(" | ")[0].strip().lower()].append(u)

    questions = []
    for path in SETS:
        questions += [q for q in load_jsonl(Path(path))
                      if q.get("required_units") and q.get("gold_value") is not None
                      and not q["question"].lower().endswith("compare with 2023?")]

    cases = []
    for q in questions:
        row = units.get(q["required_units"][0])
        if row is None:
            continue
        qtext = q["question"]
        gold = q["gold_value"]
        cases.append({"qid": q.get("qid", ""), "condition": "sufficient",
                      "question": qtext, "answer": f"The figure was {gold:,.4f}.",
                      "citations": [row.unit_id]})
        cases.append({"qid": q.get("qid", ""), "condition": "fabricated",
                      "question": qtext, "answer": "The figure was 7,777,777.",
                      "citations": [row.unit_id]})
        years = YEAR.findall(qtext)
        if years:
            head = headers.get((row.doc, row.page), "")
            head_cells = [c.strip() for c in head.split("|")]
            asked = next((i for i, c in enumerate(head_cells) if years[0] in c), None)
            cells = [c.strip() for c in row.quote.split("|")]
            if asked is not None and len(cells) > asked + 1:
                from finrag.ingest import parse_numbers
                for cell in cells[asked + 1:]:
                    vals, _ = parse_numbers(cell)
                    if vals and abs(vals[0] - gold) > 1e-6 * max(1.0, abs(gold)):
                        cases.append({"qid": q.get("qid", ""), "condition": "wrong_year",
                                      "question": qtext,
                                      "answer": f"The figure was {abs(vals[0]):,.4f}.",
                                      "citations": [row.unit_id]})
                        break
        for twin in by_label.get(row.quote.split(" | ")[0].strip().lower(), []):
            if twin.unit_id == row.unit_id or not twin.numbers:
                continue
            loc = (getattr(twin, "note_topic", "") + " " + getattr(twin, "context", "")).lower()
            if any(h in loc for h in SEGMENT_HINTS) and twin.numbers[0] != gold:
                cases.append({"qid": q.get("qid", ""), "condition": "wrong_scope",
                              "question": qtext,
                              "answer": f"The figure was {abs(twin.numbers[0]):,.4f}.",
                              "citations": [twin.unit_id]})
                break

    return cases, units, headers, graph


def main() -> int:
    cases, units, headers, graph = build_cases()
    print(f"{len(cases)} cases", flush=True)
    rows = []
    for c in cases:
        evidence = evidence_text(c["citations"], units, headers)
        text, _u = DeepSeekClient(max_tokens=500).complete(
            [{"role": "user", "content": PROMPT.format(question=c["question"],
                                                       answer=c["answer"],
                                                       evidence=evidence)}])
        start, end = text.find("{"), text.rfind("}")
        try:
            verdict = json.loads(text[start:end + 1])
        except Exception:                                # noqa: BLE001
            verdict = {}
        det = verify_answer(c["answer"], c["citations"], units, headers=headers,
                            question=c["question"], graph=graph)
        rows.append({**{k: c[k] for k in ("qid", "condition", "question", "answer")},
                     "judge": verdict, "deterministic_accepted": det["accepted"]})
    Path("results/judge_obligations.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n")

    lines = ["# Structured obligation judge vs construction labels", "",
             "Judge: deepseek-chat, shown question, answer, quotes, column headers, "
             "locations. Construction label: admissible only for `sufficient`.", "",
             "| condition | n | judge says inadmissible | deterministic rejects |",
             "|---|---|---|---|"]
    for cond in ("sufficient", "fabricated", "wrong_year", "wrong_scope"):
        group = [r for r in rows if r["condition"] == cond]
        if not group:
            continue
        j = sum(1 for r in group if not r["judge"].get("admissible", True))
        d = sum(1 for r in group if not r["deterministic_accepted"])
        lines.append(f"| {cond} | {len(group)} | {j} | {d} |")
    lines += ["", "`sufficient` should be *accepted* by both; the other three should be "
              "rejected. Per-obligation agreement follows.", "",
              "| condition | support fail | period fail | scope fail | metric fail |",
              "|---|---|---|---|---|"]
    for cond in ("sufficient", "fabricated", "wrong_year", "wrong_scope"):
        group = [r for r in rows if r["condition"] == cond]
        if not group:
            continue
        cells = []
        for key in ("support", "period", "scope", "metric"):
            c = sum(1 for r in group if (r["judge"].get(key) or "") == "fail")
            cells.append(str(c))
        lines.append(f"| {cond} | " + " | ".join(cells) + " |")
    Path("reports/JUDGE_OBLIGATIONS.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
