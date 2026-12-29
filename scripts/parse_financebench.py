#!/usr/bin/env python3
"""Parse the FinanceBench PDFs (shardable, resume-safe, no OCR)."""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

import pymupdf

PDFS = Path("samples/financebench")
OUT = Path("annotations/corpus/financebench")
PYTHON = sys.executable


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", default="0/1")
    args = ap.parse_args()
    shard, total = (int(x) for x in args.shard.split("/"))
    OUT.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(PDFS.glob("*.pdf"))[shard::total]
    for i, pdf in enumerate(pdfs, start=1):
        dest = OUT / f"{pdf.stem}_units.jsonl"
        if dest.exists() and dest.stat().st_size > 0:
            continue
        if dest.with_suffix(".timeout").exists():
            continue
        with pymupdf.open(pdf) as doc:
            pages = doc.page_count
        t0 = time.time()
        try:
            result = subprocess.run(
                [PYTHON, "-u", "scripts/build_unit_corpus.py", "--pdf", str(pdf),
                 "--out", str(dest), "--to", str(min(pages, 400))],
                capture_output=True, text=True, timeout=900)
            ok = result.returncode == 0
        except subprocess.TimeoutExpired:
            dest.with_suffix(".timeout").write_text("timeout")
            print(f"[{i}/{len(pdfs)}] {pdf.stem}: TIMEOUT", flush=True)
            continue
        units = sum(1 for _ in dest.open()) if dest.exists() else 0
        print(f"[{i}/{len(pdfs)}] {pdf.stem}: {pages} pp -> {units} units "
              f"{time.time()-t0:.0f}s" + ("" if ok else " FAILED"), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
