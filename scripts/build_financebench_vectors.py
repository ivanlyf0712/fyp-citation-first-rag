#!/usr/bin/env python3
"""Dense index for the FinanceBench documents (one cache per document)."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.vectors import UnitIndex  # noqa: E402

UNITS = Path("annotations/corpus/financebench")
CACHE = Path("annotations/vectors/financebench")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    files = sorted(UNITS.glob("*_units.jsonl"))
    if args.limit:
        files = files[:args.limit]
    for i, path in enumerate(files, start=1):
        dest = CACHE / f"{path.stem.replace('_units', '')}.npz"
        if dest.exists():
            continue
        t0 = time.time()
        units = [SimpleNamespace(**u) for u in load_jsonl(path)]
        index = UnitIndex.build(units, batch=64)
        np.savez_compressed(dest, vectors=index.vectors,
                            unit_ids=np.array(index.unit_ids))
        print(f"[{i}/{len(files)}] {path.stem}: {len(units)} units in "
              f"{time.time()-t0:.0f}s", flush=True)
    print("done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
