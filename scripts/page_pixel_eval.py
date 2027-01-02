#!/usr/bin/env python3
"""Page retrieval from pixels: pooled CLIP vs tiled CLIP (no OCR, no text layer).

PAGE_IMAGE_ARM.md measured the pooled CLIP page retriever: the top-2 pages
contain the gold page for 19/65 questions. That is a resolution problem — one
224-px vector for a whole page cannot hold a table cell. This is the cheap
pixel-level fix: tile the page, embed each tile with the same model, and score
a page by its best-matching tile (a late-interaction proxy). The text layer is
never read.

    python scripts/page_pixel_eval.py --grids 2x3,3x3
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pymupdf
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402

PDF = Path("samples/bohai_bank_annual_2024.pdf")
CACHE = Path("annotations/clip_pages.npz")
MODEL_ID = "openai/clip-vit-base-patch32"


def gold_pages(questions: list, unit_rows: list) -> list[set[int]]:
    """Every page whose units hold the gold number (the PAGE_IMAGE_ARM ceiling)."""
    out = []
    for q in questions:
        gold = q.get("gold_value")
        pages = set()
        if gold is not None:
            for u in unit_rows:
                if any(value_matches(float(n), float(gold))
                       for n in (u.get("numbers") or [])):
                    pages.add(u["page"])
        out.append(pages)
    return out


def coverage(ranks: list[list[int]], golds: list[set[int]]) -> dict[int, str]:
    out = {}
    for k in (1, 2, 3, 5):
        hits = sum(1 for ranked, gold in zip(ranks, golds)
                   if set(ranked[:k]) & gold)
        out[k] = f"{hits}/{len(golds)}"
    return out


def rank_pages(scores: np.ndarray, k: int = 10) -> list[list[int]]:
    order = np.argsort(-scores, axis=1)
    return [[int(page) + 1 for page in row[:k]] for row in order]


def tile_page(image, rows: int, cols: int):
    width, height = image.size
    out = []
    for r in range(rows):
        for c in range(cols):
            left, right = c * width // cols, (c + 1) * width // cols
            top, bottom = r * height // rows, (r + 1) * height // rows
            out.append(image.crop((left, top, right, bottom)))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default="annotations/questions_bohai_65_v5.jsonl")
    ap.add_argument("--units", default="annotations/corpus/units.jsonl")
    ap.add_argument("--grids", default="2x3,3x3")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--out", default="reports/PAGE_PIXELS.md")
    args = ap.parse_args()

    from PIL import Image
    from transformers import CLIPModel, CLIPProcessor

    questions = load_jsonl(Path(args.questions))
    unit_rows = [json.loads(line) for line in Path(args.units).read_text().splitlines()
                 if line.strip()]
    golds = gold_pages(questions, unit_rows)
    print(f"{len(questions)} questions, {sum(1 for g in golds if g)} with gold pages",
          flush=True)

    model = CLIPModel.from_pretrained(MODEL_ID)
    processor = CLIPProcessor.from_pretrained(MODEL_ID)
    model.eval()
    with torch.no_grad():
        q_in = processor(text=[q["question"] for q in questions],
                         return_tensors="pt", padding=True)
        q_vecs = model.get_text_features(**q_in).pooler_output
        q_vecs = q_vecs / q_vecs.norm(dim=-1, keepdim=True)
    q_vecs = q_vecs.numpy()

    methods: dict[str, list[list[int]]] = {}
    if CACHE.exists():
        data = np.load(CACHE, allow_pickle=True)
        vecs = data["vecs"].astype(np.float32)
        vecs = vecs / np.linalg.norm(vecs, axis=1, keepdims=True)
        methods["pooled, 80 dpi (published)"] = rank_pages(q_vecs @ vecs.T)

    def embed(batch) -> np.ndarray:
        with torch.no_grad():
            inputs = processor(images=batch, return_tensors="pt")
            feats = model.get_image_features(**inputs).pooler_output
        return (feats / feats.norm(dim=-1, keepdim=True)).numpy()

    grids = [tuple(int(x) for x in grid.lower().split("x"))
             for grid in args.grids.split(",")]
    pooled, tile_vecs = [], {grid: [] for grid in grids}
    # one page at a time: 277 full pages at 150 dpi would otherwise sit in RAM
    with pymupdf.open(PDF) as doc:
        for page_no, page in enumerate(doc, start=1):
            pix = page.get_pixmap(dpi=args.dpi)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            pooled.append(embed([image])[0])
            for grid in grids:
                rows, cols = grid
                tile_vecs[grid].append(embed(tile_page(image, rows, cols)))
            if page_no % 25 == 0:
                print(f"encoded page {page_no}/{len(doc)}", flush=True)
    print(f"rendered and encoded {len(pooled)} pages at {args.dpi} dpi", flush=True)

    pooled = np.array(pooled, dtype=np.float32)
    methods[f"pooled, {args.dpi} dpi"] = rank_pages(q_vecs @ pooled.T)

    for grid in grids:
        # page score = best tile for this question
        scores = np.empty((len(questions), len(pooled)), dtype=np.float32)
        for j, feats in enumerate(tile_vecs[grid]):
            scores[:, j] = (q_vecs @ feats.T).max(axis=1)
        methods[f"tiled {grid[0]}x{grid[1]}, {args.dpi} dpi"] = rank_pages(scores)
        print(f"tiled {grid[0]}x{grid[1]}: done", flush=True)

    lines = ["# Page retrieval from pixels — pooled vs tiled CLIP", "",
             f"{len(questions)} questions (bank v5); gold = every page whose units hold "
             "the gold number; CLIP ViT-B/32; no OCR and no text layer.", "",
             "| method | top-1 | top-2 | top-3 | top-5 |", "|---|---|---|---|---|"]
    for name, ranks in methods.items():
        cov = coverage(ranks, golds)
        lines.append(f"| {name} | {cov[1]} | {cov[2]} | {cov[3]} | {cov[5]} |")
    base = ("pooled, 80 dpi (published)" if "pooled, 80 dpi (published)" in methods
            else f"pooled, {args.dpi} dpi")
    tiled_name = next((name for name in methods if name.startswith("tiled 3x3")), None)
    if tiled_name:
        b, t = coverage(methods[base], golds), coverage(methods[tiled_name], golds)
        lines += ["", "## Reading", "",
                  "Tiling is a cheap pixel-level gain with the same CLIP weights and no "
                  f"OCR: gold-page coverage moves from {b[1]} to {t[1]} at top-1 and "
                  f"from {b[2]} to {t[2]} at top-2 ({base} -> {tiled_name}). It is still "
                  "a generic image-text model, not a document retriever trained for "
                  "page patches (ColPali), and the text-layer retriever is still "
                  "well ahead. The page-image arm's 16/65 used pooled retrieval "
                  "(ceiling 19/65); rerunning that arm on the tiled retriever is the "
                  "next measurement.", ""]
    else:
        lines += ["", "## Reading", "",
                  "Each page image is embedded once per tile instead of once per page, "
                  "and the best tile answers the question. No OCR is involved.", ""]
    Path(args.out).write_text("\n".join(lines) + "\n")
    Path("results").mkdir(exist_ok=True)
    rows = []
    for i, q in enumerate(questions):
        row = {"qid": q["qid"], "question": q["question"],
               "gold_pages": sorted(golds[i])}
        for name, ranks in methods.items():
            first = next((p for p in ranks[i] if p in golds[i]), None)
            row[name + " top5"] = ranks[i][:5]
            row[name + " rank"] = (ranks[i].index(first) + 1) if first else None
        rows.append(row)
    Path("results/page_pixels.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in rows) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
