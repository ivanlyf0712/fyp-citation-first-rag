#!/usr/bin/env python3
"""Breadth test: auto-generated label questions for every parsed filing.

For each filing, pick rows with clean labels and a number, and ask
"What was the <label> in <year>?" with gold = the row's value. Six per filing.
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.real_eval import load_jsonl  # noqa: E402

CJK = re.compile(r"[\u4e00-\u9fff]")
YEAR = re.compile(r"\b(20\d{2})\b")
BAD = re.compile(r"(^|\s)\(?\d+\)?$|^\d|total|average|average$", re.I)


def clean(label: str) -> bool:
    label = label.strip()
    if not (3 <= len(label) <= 80) or not re.search(r"[A-Za-z\u4e00-\u9fff]", label):
        return False
    if label.lower() in ("total", "total assets", "total liabilities"):
        return False
    if label.endswith(")") and label[-4:-1].strip().isdigit():
        return False
    if re.match(r"^\d", label):
        return False
    return True


def main() -> int:
    files = [Path("annotations/corpus/units.jsonl"),
             Path("annotations/corpus/bochk_units.jsonl"),
             Path("annotations/corpus/tencent_units.jsonl"),
             Path("annotations/corpus/hkex_annual_2024_units.jsonl"),
             Path("annotations/corpus/mtr_annual_2024_units.jsonl"),
             Path("annotations/corpus/cmb_annual_2024_units.jsonl"),
             Path("annotations/corpus/cnooc_annual_2024_units.jsonl"),
             Path("annotations/corpus/hsbc_units.jsonl")]
    files += sorted(Path("annotations/corpus/extra").glob("*_units.jsonl"))
    out = []
    random.seed(11)
    per_doc = 6
    for path in files:
        if not path.exists():
            continue
        units = load_jsonl(path)
        rows = [u for u in units if u.get("source") == "docling-row" and u.get("numbers")]
        # labels that occur only once make unambiguous questions
        counts: dict[str, int] = {}
        for u in rows:
            lab = u["quote"].split(" | ")[0].strip().lower()
            counts[lab] = counts.get(lab, 0) + 1
        headers = {}
        for u in sorted(rows, key=lambda x: (-x["bbox"][3], x["bbox"][0])):
            headers.setdefault(u["page"], u["quote"])
        picks = []
        for u in rows:
            label = u["quote"].split(" | ")[0].strip()
            if not clean(label) or counts[label.lower()] != 1 or len(u["numbers"]) > 6:
                continue
            if not (abs(u["numbers"][0]) >= 1):
                continue
            picks.append((u, label))
        random.shuffle(picks)
        picks = picks[:per_doc]
        for i, (u, label) in enumerate(picks, start=1):
            year = ""
            header = headers.get(u["page"], "")
            years = YEAR.findall(header)
            if years:
                year = years[0]
            if CJK.search(label):
                question = f"{year}年的{label}是多少？" if year else f"{label}是多少？"
            else:
                question = (f"What was the {label} in {year}?" if year
                            else f"What was the {label}?")
            out.append({"qid": f"{path.stem}-{i:02d}", "question": question,
                        "gold_value": u["numbers"][0], "required_units": [u["unit_id"]],
                        "doc": path.name.replace("_units.jsonl", ".pdf"),
                        "set": "corpus-auto"})
    path_out = Path("annotations/questions_corpus_auto.jsonl")
    path_out.write_text("\n".join(json.dumps(q, sort_keys=True) for q in out) + "\n")
    docs = len({q["doc"] for q in out})
    print(f"{len(out)} questions across {docs} filings -> {path_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
