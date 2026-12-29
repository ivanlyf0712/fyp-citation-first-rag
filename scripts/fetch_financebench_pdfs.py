#!/usr/bin/env python3
"""Download the 84 FinanceBench source PDFs (open 150-question subset)."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import requests

OUT = Path("samples/financebench")
ROWS = Path("annotations/external/financebench.jsonl")


def safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name)[:80]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    docs = {}
    for line in ROWS.read_text().splitlines():
        r = json.loads(line)
        docs.setdefault(r["doc_name"], r["doc_link"])
    print(f"{len(docs)} documents")
    for i, (name, url) in enumerate(sorted(docs.items()), start=1):
        dest = OUT / (safe(name) + ".pdf")
        if dest.exists() and dest.stat().st_size > 50_000:
            continue
        try:
            r = requests.get(url, timeout=180, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code != 200 or len(r.content) < 20_000:
                print(f"[{i}/{len(docs)}] {name}: HTTP {r.status_code} {len(r.content)}", flush=True)
                continue
            dest.write_bytes(r.content)
            print(f"[{i}/{len(docs)}] {name}: {len(r.content)/1e6:.1f} MB", flush=True)
        except Exception as exc:                          # noqa: BLE001
            print(f"[{i}/{len(docs)}] {name}: FAILED {exc}", flush=True)
        time.sleep(0.3)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
