#!/usr/bin/env python3
"""Audit the 65-question bank with an LLM item auditor + local rule checks.

For each item: is it well-posed given its gold row? If not, why (measure /
period / scope / other), what alternative rows would be equally acceptable, and
how should the question be rewritten. Humans adjudicate; the judge never sets gold.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict, Counter
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402

PROMPT = """You are an auditor of a question-answer benchmark for financial reports.

Question: {question}
Gold answer: {gold}
Gold row: "{row}"
Column header: {header}

Is this question well posed with this gold row? Reply ONLY JSON:
{{"well_posed": true/false,
  "problems": ["ambiguous_measure" | "ambiguous_period" | "ambiguous_scope" | "other"],
  "acceptable_alternatives": ["other equally acceptable row labels or values"],
  "suggested_rewrite": "a version of the question that has one unambiguous answer, or ''",
  "notes": "one sentence"}}"""


def main() -> int:
    units = {u["unit_id"]: SimpleNamespace(**u) for u in
             attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))}
    objects = list(units.values())
    headers = {}
    for u in sorted(objects, key=lambda x: (-x.bbox[3], x.bbox[0])):
        if getattr(u, "source", "") == "docling-row":
            headers.setdefault((u.doc, u.page), u.quote)
    by_label = defaultdict(list)
    for u in objects:
        if getattr(u, "source", "") == "docling-row":
            by_label[u.quote.split(" | ")[0].strip().lower()].append(u)

    qs = load_jsonl(Path("annotations/questions_bohai_65.jsonl"))
    out = []
    for i, q in enumerate(qs, start=1):
        row = units[q["required_units"][0]]
        label = row.quote.split(" | ")[0].strip()
        header = headers.get((row.doc, row.page), "")
        text, _u = DeepSeekClient(max_tokens=400).complete(
            [{"role": "user", "content": PROMPT.format(
                question=q["question"], gold=f"{q['gold_value']:,.2f}",
                row=row.quote[:200], header=header)}])
        a, b = text.find("{"), text.rfind("}")
        try:
            verdict = json.loads(text[a:b + 1])
        except Exception:                                # noqa: BLE001
            verdict = {"well_posed": None, "problems": [], "notes": text[:120]}
        twins = []
        for t in by_label.get(label.lower(), []):
            if t.unit_id != row.unit_id and t.numbers and t.numbers[0] != q["gold_value"]:
                twins.append({"page": t.page, "value": t.numbers[0], "label": label})
        local = {
            "year_named": bool(re.search(r"\b20\d{2}\b", q["question"])),
            "header_years": bool(re.search(r"\b20\d{2}\b", header)),
            "measure_words": sorted(set(w.lower() for w in re.findall(
                r"gross|net|before|after|prov|total|average", q["question"] + " " + label,
                flags=re.I))),
            "same_label_twins": twins[:3],
        }
        out.append({**q, "label": label, "verdict": verdict, "local": local})
        if i % 10 == 0:
            print(f"{i}/{len(qs)}", flush=True)

    path = Path("annotations/questions_bohai_65_audit.jsonl")
    path.write_text("\n".join(json.dumps(r) for r in out) + "\n")

    flagged = [r for r in out if r["verdict"].get("well_posed") is False]
    probs = Counter(p for r in flagged for p in r["verdict"].get("problems", []))
    lines = ["# Question-bank audit (65 items)", "",
             f"Auditor: `deepseek-chat`; **{len(flagged)}/{len(out)} items flagged as not "
             "well-posed**; humans adjudicate the flags; the auditor never sets gold.", "",
             "| problem | count |", "|---|---|"]
    for p, c in probs.most_common():
        lines.append(f"| {p} | {c} |")
    lines += ["", "| qid | question | gold | problem | suggested rewrite |",
              "|---|---|---|---|---|"]
    for r in flagged:
        v = r["verdict"]
        lines.append(f"| {r['qid']} | {r['question'][:60]} | {r['gold_value']:,.0f} | "
                     f"{', '.join(v.get('problems', []))} | "
                     f"{(v.get('suggested_rewrite') or '')[:70]} |")
    Path("reports/AUDIT_QUESTION_BANK.md").write_text("\n".join(lines) + "\n")
    print(f"flagged {len(flagged)}/{len(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
