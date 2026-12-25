#!/usr/bin/env python3
"""Merge every parsed filing into one corpus; write statistics."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.real_eval import load_jsonl  # noqa: E402

FILES = [
    ("bohai_bank_annual_2024.pdf", "annotations/corpus/units.jsonl"),
    ("bochk_annual_2024.pdf", "annotations/corpus/bochk_units.jsonl"),
    ("tencent_annual_2025.pdf", "annotations/corpus/tencent_units.jsonl"),
    ("hkex_annual_2024.pdf", "annotations/corpus/hkex_annual_2024_units.jsonl"),
    ("mtr_annual_2024.pdf", "annotations/corpus/mtr_annual_2024_units.jsonl"),
    ("cmb_annual_2024.pdf", "annotations/corpus/cmb_annual_2024_units.jsonl"),
    ("cnooc_annual_2024.pdf", "annotations/corpus/cnooc_annual_2024_units.jsonl"),
    ("hsbc_annual_2024.pdf", "annotations/corpus/hsbc_units.jsonl"),
]


def main() -> int:
    out, rows = [], []
    # extras downloaded in bulk: annotations/corpus/extra/*_units.jsonl
    files = list(FILES)
    for extra in sorted(Path("annotations/corpus/extra").glob("*_units.jsonl")):
        files.append((extra.stem.replace("_units", "") + ".pdf", str(extra)))
    for doc, path in files:
        p = Path(path)
        if not p.exists():
            print("missing:", path)
            continue
        units = load_jsonl(p)
        for u in units:
            u = dict(u)
            u["doc"] = doc
            out.append(u)
        rows.append((doc, len(units), len({u["page"] for u in units}),
                     sum(1 for u in units if u.get("source") == "docling-row")))
    dest = Path("annotations/corpus/all_units.jsonl")
    dest.write_text("\n".join(json.dumps(u, sort_keys=True) for u in out) + "\n")
    print(f"{len(out):,} units -> {dest}")
    for doc, n, pages, r in rows:
        print(f"  {doc:32} {n:>7,} units {pages:>4} pages {r:>6,} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
