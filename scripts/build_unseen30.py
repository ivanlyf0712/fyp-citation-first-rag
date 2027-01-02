#!/usr/bin/env python3
"""Automated unseen-30: fresh questions written from sampled rows, evidence-first.

Rows are sampled across the report, excluding every row already used by the
frozen bank. The gold value is the row's 2024 column read through the parsed
header (not the first number in the quote, which can be a label digit such as
"Tier 1"). Every generated question and every quality-gate verdict is logged in
annotations/unseen30_build_log.jsonl; the set is written only if 30 survive.
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.ingest import parse_numbers  # noqa: E402
from finrag.llm import DeepSeekClient, parse_turn  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.verify import column_map  # noqa: E402

PROMPT = """You write ONE question for a financial-report QA benchmark.

Row: "{row}"
Column header: {header}
Section: {section}

Write one natural question, one sentence ending in "?", that is answered by the
2024 value of this row. Rephrase the row label as an analyst would ask it; do
not copy the label verbatim, and do not include numbers from the row.
If no clear question can be made, reply {{"question": ""}}.
Reply JSON only: {{"question": "..."}}"""


def gold_2024(header: str, row_quote: str) -> float | None:
    """The row's value in the 2024 column, through the header mapping."""
    mapping = column_map(header, row_quote)
    if not mapping:
        return None
    cells = [c.strip() for c in row_quote.split("|")]
    for year, index in mapping:
        if year == "2024" and index < len(cells):
            values, _flag = parse_numbers(cells[index])
            if values:
                return values[0]
    return None


def main() -> int:
    random.seed(31)
    units = [SimpleNamespace(**u) for u in
             attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))]
    used = set()
    for q in load_jsonl(Path("annotations/questions_bohai_65_v6.jsonl")):
        used.update(q.get("required_units") or [])
    rows = [u for u in units if getattr(u, "source", "") == "docling-row"
            and u.unit_id not in used]
    headers = {}
    for u in sorted(rows, key=lambda x: (-x.bbox[3], x.bbox[0])):
        headers.setdefault(u.page, u.quote)

    BAD = re.compile(
        r"^(19|20)\d{2}$|december 31|balance at|closing balance|opening balance"
        r"|^others?$|\(\d+\)$|\d{3,}[,.]?\d*\s*(?:-|to)\s*(?:hkd|usd|rmb)?\s*\d",
        re.I)

    def clean(label: str) -> bool:
        return (3 <= len(label) <= 70 and bool(re.search(r"[A-Za-z]", label))
                and not re.match(r"^\d", label)
                and not BAD.search(label)
                and not label.lower().startswith(("total", "sub-total",
                                                  "current", "non-current")))

    picks = []
    for page in sorted({u.page for u in rows}):
        cands = [u for u in rows if u.page == page
                 and clean(u.quote.split(" | ")[0].strip())
                 and gold_2024(headers.get(page, ""), u.quote) is not None]
        cands = [u for u in cands
                 if not (1990 <= abs(gold_2024(headers.get(page, ""), u.quote)) <= 2030)
                 and not ("december" in u.quote.split(" | ")[0].lower())
                 and not re.search(r"(19|20)\d{2}", u.quote.split(" | ")[0])]
        if cands:
            random.shuffle(cands)
            picks.extend(cands[:5])
    random.shuffle(picks)
    picks = picks[:400]

    out, log = [], []
    for i, u in enumerate(picks, start=1):
        label = u.quote.split(" | ")[0].strip()
        gold = gold_2024(headers.get(u.page, ""), u.quote)
        entry = {"row": u.unit_id, "page": u.page, "label": label, "gold": gold}
        try:
            text, _ = DeepSeekClient(max_tokens=300).complete(
                [{"role": "user", "content": PROMPT.format(
                    row=u.quote[:200], header=headers.get(u.page, "")[:120],
                    section=getattr(u, "section", "")[:120])}])
            turn = parse_turn(text) or {}
            question = str(turn.get("question", "")).strip()
        except Exception:                               # noqa: BLE001
            question = ""
        entry["question"] = question
        if not question or label.lower() in question.lower():
            entry["gate"] = "no_question_or_label_leak"
            log.append(entry)
            continue
        if re.search(r"\d", re.sub(r"(?:19|20)\d{2}", "", question)):
            entry["gate"] = "question_contains_digits"
            log.append(entry)
            continue
        try:
            vtext, _ = DeepSeekClient(max_tokens=200).complete(
                [{"role": "user", "content":
                  f"Question: {question}\nRow: {u.quote[:200]}\nHeader: "
                  f"{headers.get(u.page, '')[:120]}\nIs this question well posed "
                  'with the 2024 value of this row as the unique answer? Reply JSON '
                  'only: {"well_posed": true/false, "reason": "..."}'}])
            vturn = parse_turn(vtext) or {}
            entry["gate"] = "well_posed" if vturn.get("well_posed") is True else "rejected"
            entry["reason"] = vturn.get("reason", "")
            entry["gate_evidence"] = vturn
            if vturn.get("well_posed") is not True:
                log.append(entry)
                continue
        except Exception:                               # noqa: BLE001
            entry["gate"] = "error"
            log.append(entry)
            continue
        out.append({"qid": f"N{len(out)+1:02d}", "question": question,
                    "gold_value": gold, "gold_source": "2024 column (header-aligned)",
                    "required_units": [u.unit_id], "set": "unseen-model",
                    "label": label, "page": u.page,
                    "generator": "deepseek-chat, evidence-first"})
        log.append(entry)
        if len(out) >= 30:
            break
        print(i, u.page, label[:40], "->", question[:70], flush=True)

    Path("annotations/unseen30_build_log.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in log) + "\n")
    if len(out) < 30:
        print(f"only {len(out)} well-posed questions; set not overwritten")
        return 1
    Path("annotations/questions_bohai_unseen30.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in out) + "\n")
    print("wrote", len(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
