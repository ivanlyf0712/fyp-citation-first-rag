#!/usr/bin/env python3
"""Validate a filled blind-30 sheet and turn it into a question file.

    .venv314/bin/python scripts/validate_blind_set.py \
        --csv annotations/blind_30_template.csv \
        --out annotations/questions_blind30.jsonl

Every row must name a question, page, row label, column and value. The script
finds the row unit on that page whose label matches and whose value is in the
named column, then writes qid / question / gold_value / required_units in the
same shape as the other question sets. It fails with a list of problems if the
sheet is incomplete, so a half-filled sheet cannot silently become a test set.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.ingest import parse_numbers  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.verify import column_map, value_matches  # noqa: E402

REQUIRED = ("qid", "question", "page", "row_label", "column", "value")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="annotations/blind_30_template.csv")
    ap.add_argument("--units", default="annotations/corpus/units.jsonl")
    ap.add_argument("--pdf", default="samples/bohai_bank_annual_2024.pdf")
    ap.add_argument("--out", default="annotations/questions_blind30.jsonl")
    args = ap.parse_args()

    rows = list(csv.DictReader(Path(args.csv).open(newline="")))
    errors: list[str] = []
    if len(rows) != 30:
        errors.append(f"expected 30 rows, found {len(rows)}")
    if not Path(args.units).exists():
        print(f"units file not found: {args.units}")
        return 1
    ops = [SimpleNamespace(**u) for u in attach_sections(load_jsonl(args.units))]
    rows_by_page: dict[int, list] = {}
    for u in ops:
        if getattr(u, "source", "") == "docling-row":
            rows_by_page.setdefault(u.page, []).append(u)
    headers = {}
    for u in sorted(ops, key=lambda x: (-x.bbox[3], x.bbox[0])):
        if getattr(u, "source", "") == "docling-row":
            headers.setdefault((u.doc, u.page), u.quote)
    n_pages = len(pymupdf.open(args.pdf))

    out = []
    for line_no, row in enumerate(rows, start=2):
        missing = [k for k in REQUIRED if not str(row.get(k, "") or "").strip()]
        if missing:
            errors.append(f"line {line_no} ({row.get('qid', '?')}): missing {', '.join(missing)}")
            continue
        qid = row["qid"].strip()
        if qid != f"B{line_no - 1:02d}":
            errors.append(f"line {line_no}: expected qid B{line_no - 1:02d}, got {qid}")
        try:
            page = int(row["page"])
            if not 1 <= page <= n_pages:
                raise ValueError
        except ValueError:
            errors.append(f"line {line_no} ({qid}): page must be 1..{n_pages}")
            continue
        text_value = row["value"].replace(",", "").replace("(", "-").replace(")", "")
        parsed = re.search(r"[-+]?\d+(?:\.\d+)?", text_value)
        if not parsed:
            errors.append(f"line {line_no} ({qid}): value is not a number")
            continue
        value = float(parsed.group(0))
        label = row["row_label"].strip().lower()
        candidates = []
        for u in rows_by_page.get(page, []):
            ulabel = u.quote.split(" | ")[0].strip().lower()
            if ulabel != label:
                continue
            if any(value_matches(n, value) for n in (u.numbers or [])):
                candidates.append(u)
        if len(candidates) != 1:
            errors.append(f"line {line_no} ({qid}): {len(candidates)} row(s) on page {page} "
                          f"match label/value '{row['row_label']}' {row['value']}")
            continue
        unit = candidates[0]
        human_col = str(row["column"]).strip()
        year_match = re.search(r"(19|20)\d{2}", human_col)
        year = year_match.group(0) if year_match else ""
        mapping = column_map(headers.get((unit.doc, unit.page), ""), unit.quote)
        cell_value = None
        if mapping:
            cells = [c.strip() for c in unit.quote.split("|")]
            for y, idx in mapping:
                if y == year and idx < len(cells):
                    vals, _flag = parse_numbers(cells[idx])
                    if vals:
                        cell_value = vals[0]
        if cell_value is None:
            errors.append(f"line {line_no} ({qid}): value is not in the '{human_col}' "
                          f"column (or the header/cells are not aligned)")
            continue
        if not value_matches(value, cell_value):
            errors.append(f"line {line_no} ({qid}): value {value} is not '{human_col}' "
                          f"cell {cell_value}")
            continue
        out.append({
            "qid": qid, "question": row["question"].strip(), "gold_value": cell_value,
            "required_units": [unit.unit_id], "set": "blind30",
            "page": page, "row_label": row["row_label"].strip(), "column": human_col,
            "unit": (row.get("unit") or "").strip(),
            "doc_type": (row.get("doc_type") or "").strip(),
            "multi_hop": (row.get("multi_hop") or "").strip(),
            "chart": (row.get("chart") or "").strip(),
            "ambiguity": (row.get("ambiguity") or "").strip(),
            "notes": (row.get("notes") or "").strip(),
        })

    if errors:
        print(f"{len(errors)} problem(s):")
        for e in errors:
            print(" -", e)
    if errors or len(out) != 30:
        print(f"not written: {len(out)} valid rows of 30")
        return 1
    Path(args.out).write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in out) + "\n")
    print(f"written {len(out)} questions to {args.out}; ready for score_agent.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
