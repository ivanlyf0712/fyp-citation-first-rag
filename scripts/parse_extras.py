#!/usr/bin/env python3
"""Parse every PDF in samples/extra that has no unit file yet (resume-safe)."""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import pymupdf

EXTRA = Path("samples/extra")
OUT = Path("annotations/corpus/extra")
PYTHON = sys.executable


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(EXTRA.glob("*.pdf"))
    for i, pdf in enumerate(pdfs, start=1):
        dest = OUT / f"{pdf.stem}_units.jsonl"
        if dest.exists() and dest.stat().st_size > 0:
            continue
        with pymupdf.open(pdf) as doc:
            pages = doc.page_count
        t0 = time.time()
        result = subprocess.run(
            [PYTHON, "-u", "scripts/build_unit_corpus.py", "--pdf", str(pdf),
             "--out", str(dest), "--to", str(min(pages, 400))],
            capture_output=True, text=True)
        units = sum(1 for _ in dest.open()) if dest.exists() else 0
        print(f"[{i}/{len(pdfs)}] {pdf.name}: {pages} pp → {units} units "
              f"in {time.time()-t0:.0f}s" +
              ("" if result.returncode == 0 else f" FAILED {result.stderr[-200:]}"),
              flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
