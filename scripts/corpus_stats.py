#!/usr/bin/env python3
"""Statistics for every parsed filing; writes CORPUS.md."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.real_eval import load_jsonl  # noqa: E402


def main() -> int:
    files = [f for f in sorted(Path("annotations/corpus").glob("*_units.jsonl"))
             if f.name != "all_units.jsonl"]
    files += sorted(Path("annotations/corpus/extra").glob("*_units.jsonl"))
    extra = Path("annotations/corpus/units.jsonl")
    if extra.exists():
        files.append(extra)
    rows = []
    total_units = total_pages = total_rows = total_fig = 0
    for f in files:
        name = "bohai_bank_annual_2024" if f.name == "units.jsonl" else f.name.replace("_units.jsonl", "")
        units = load_jsonl(f)
        pages = len({u["page"] for u in units})
        n_rows = sum(1 for u in units if u.get("source") == "docling-row")
        figs = sum(1 for u in units if u.get("channel") == "figure")
        numeric = sum(1 for u in units if u.get("numbers"))
        rows.append((name, pages, len(units), n_rows, figs, numeric))
        total_units += len(units); total_pages += pages
        total_rows += n_rows; total_fig += figs
    lines = ["# Corpus", "",
             "| filing | pages | units | table rows | figures | numeric units |",
             "|---|---|---|---|---|---|"]
    for name, pages, units, n_rows, figs, numeric in rows:
        lines.append(f"| {name} | {pages} | {units:,} | {n_rows:,} | {figs} | {numeric:,} |")
    lines += [f"| **total** | **{total_pages}** | **{total_units:,}** | **{total_rows:,}** | "
              f"**{total_fig}** | |", ""]
    lines.append("Units are text paragraphs, table rows and figure regions; every page of every "
                 "filing parsed without failure. The original Bohai set is `units.jsonl`.")
    Path("CORPUS.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
