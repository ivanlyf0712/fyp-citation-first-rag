#!/usr/bin/env python3
"""Automated unseen-30: fresh questions written from sampled rows, evidence-first."""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.llm import DeepSeekClient, parse_turn  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402

PROMPT = """You write ONE question for a financial-report QA benchmark.

Row: "{row}"
Column header: {header}
Section: {section}

Write one natural question, one sentence ending in "?", that is answered by the
2024 value of this row. Rephrase the row label as an analyst would ask it; do
not copy the label verbatim, and do not include numbers from the row.
If no clear question can be made, reply {{"question": ""}}.
Reply JSON only: {{"question": "..."}}"""


def main() -> int:
    random.seed(31)
    units = [SimpleNamespace(**u) for u in
             attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))]
    used = set()
    for q in load_jsonl(Path("annotations/questions_bohai_65_v6.jsonl")):
        used.update(q.get("required_units") or [])
    rows = [u for u in units if getattr(u, "source", "") == "docling-row"
            and u.unit_id not in used and getattr(u, "numbers", None)]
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
                and not label.lower().startswith(("total", "sub-total", "current", "non-current")))

    picks = []
    for page in sorted({u.page for u in rows}):
        cands = [u for u in rows if u.page == page
                 and clean(u.quote.split(" | ")[0].strip())
                 and "2024" in headers.get(page, "")
                 and abs(u.numbers[0]) >= 1]
        cands = [u for u in cands
                 if not (1990 <= abs(u.numbers[0]) <= 2030)
                 and not ("december" in u.quote.split(" | ")[0].lower())
                 and not re.search(r"(19|20)\d{2}", u.quote.split(" | ")[0])
                 and not u.quote.split(" | ")[0].strip().lower().startswith("stage")]
        if cands:
            random.shuffle(cands)
            picks.extend(cands[:3])
    random.shuffle(picks)
    picks = picks[:200]

    out = []
    for i, u in enumerate(picks, start=1):
        label = u.quote.split(" | ")[0].strip()
        try:
            text, _ = DeepSeekClient(max_tokens=300).complete(
                [{"role": "user", "content": PROMPT.format(
                    row=u.quote[:200], header=headers.get(u.page, "")[:120],
                    section=getattr(u, "section", "")[:120])}])
            turn = parse_turn(text) or {}
            question = str(turn.get("question", "")).strip()
        except Exception:                               # noqa: BLE001
            question = ""
        if not question or label.lower() in question.lower():
            continue
        # automated quality gate: the question must be well posed with this row
        try:
            vtext, _ = DeepSeekClient(max_tokens=200).complete(
                [{"role": "user", "content":
                  f"Question: {question}\nRow: {u.quote[:200]}\nHeader: "
                  f"{headers.get(u.page, '')[:120]}\nIs this question well posed "
                  'with the 2024 value of this row as the unique answer? Reply JSON '
                  'only: {"well_posed": true/false, "reason": "..."}'}])
            vturn = parse_turn(vtext) or {}
            if vturn.get("well_posed") is not True:
                continue
        except Exception:                               # noqa: BLE001
            continue
        out.append({"qid": f"N{len(out)+1:02d}", "question": question,
                    "gold_value": u.numbers[0], "required_units": [u.unit_id],
                    "set": "unseen-model", "label": label,
                    "page": u.page, "generator": "deepseek-chat, evidence-first"})
        if len(out) >= 30:
            break
        print(i, u.page, label[:40], "->", question[:70], flush=True)

    Path("annotations/questions_bohai_unseen30.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in out) + "\n")
    print("wrote", len(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
