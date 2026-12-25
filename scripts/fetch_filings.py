#!/usr/bin/env python3
"""Download annual reports from HKEXnews into samples/extra/.

Queries the HKEXnews title search for Annual Reports filed in a date window,
picks a spread of main-board and GEM companies, downloads them, and reports
page counts so the parse queue can be sized.

    python scripts/fetch_filings.py --want 40
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

import pymupdf
import requests

OUT = Path("samples/extra")
URL = "https://www1.hkexnews.hk/search/titleSearchServlet.do"


def query(from_date: str, to_date: str) -> list[dict]:
    """The endpoint returns at most 100 rows and only single-month windows work."""
    params = {"sortDir": "0", "sortByOptions": "DateTime", "category": "0",
              "market": "SEHK", "stockId": "-1", "documentType": "-1",
              "fromDate": from_date, "toDate": to_date, "title": "",
              "searchType": "0", "t1code": "40000", "t2Gcode": "-2",
              "t2code": "40100", "rowRange": "100", "lang": "EN"}
    r = requests.get(URL, params=params, timeout=30,
                     headers={"User-Agent": "Mozilla/5.0"})
    payload = json.loads(r.text)
    return json.loads(payload.get("result", "[]") or "[]")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--want", type=int, default=40)
    ap.add_argument("--start", default="2025-03-01")
    ap.add_argument("--end", default="2025-10-31")
    ap.add_argument("--max-pages", type=int, default=320)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    months = [("2025-03", "2025-03"), ("2025-04", "2025-04"), ("2025-05", "2025-05"),
              ("2025-06", "2025-06"), ("2025-07", "2025-07"),
              ("2024-03", "2024-03"), ("2024-04", "2024-04"), ("2024-05", "2024-05")]
    for month_a, month_b in months:
        frm = month_a.replace("-", "") + "01"
        to = month_b.replace("-", "") + "31"
        got = query(frm, to)
        print(month_a, len(got), flush=True)
        rows.extend(got)
        time.sleep(0.4)
    print("rows:", len(rows))
    seen, picks = set(), []
    for row in rows:
        title = (row.get("TITLE") or "").lower()
        link = row.get("FILE_LINK") or ""
        if "annual report" not in title or not link.endswith(".pdf"):
            continue
        if row["STOCK_CODE"] in seen:
            continue
        seen.add(row["STOCK_CODE"])
        picks.append(row)

    random.seed(7)
    random.shuffle(picks)
    kept = 0
    for row in picks:
        if kept >= args.want:
            break
        name = f"{row['STOCK_CODE']}_{row['STOCK_NAME'].replace(' ', '_')[:28]}.pdf"
        dest = OUT / name
        if dest.exists() and dest.stat().st_size > 100_000:
            kept += 1
            continue
        try:
            response = requests.get("https://www1.hkexnews.hk" + row["FILE_LINK"],
                                    timeout=120, headers={"User-Agent": "Mozilla/5.0"})
            if response.status_code != 200 or len(response.content) < 100_000:
                continue
            dest.write_bytes(response.content)
            with pymupdf.open(dest) as doc:
                pages = doc.page_count
            if pages < 20:
                dest.unlink()
                continue
            print(f"{name}: {pages} pages, {dest.stat().st_size/1e6:.1f} MB", flush=True)
            kept += 1
        except Exception as exc:                      # noqa: BLE001
            print(name, "failed:", exc)
    print("kept", kept)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
