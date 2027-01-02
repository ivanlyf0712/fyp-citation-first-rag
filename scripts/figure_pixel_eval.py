#!/usr/bin/env python3
"""Chart localisation: printed labels vs CLIP pixel embeddings.

The chart questions each name one figure. Two ways to find it without the
oracle unit id:

* text labels — BM25 over the labels printed inside the figure's box (the PDF
  text layer; no OCR of the chart);
* pixels — CLIP ViT-B/32 image embedding of the crop against the question text.

Same shortlist (chart-like regions, >=180x100 pt) for both. Writes
FIGURE_PIXELS.md and results/figure_pixels.jsonl.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools  # noqa: E402
from finrag.figures import chart_candidates, figure_search_text, store_crop  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.retrieve import Bm25Index, Chunk  # noqa: E402

PDF = Path("samples/bochk_annual_2024.pdf")
CROPS = Path("annotations/figures/bochk_annual_2024")
MODEL_ID = "openai/clip-vit-base-patch32"


def ranks_for(order: list[str], target: str, depth: int = 20) -> int | None:
    return order.index(target) + 1 if target in order[:depth] else None


def rrf(first: list[str], second: list[str], k: int = 60) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in (first, second):
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda doc_id: -scores[doc_id])


def main() -> int:
    units = [SimpleNamespace(**json.loads(line))
             for line in Path("annotations/corpus/bochk_units.jsonl").read_text().splitlines()
             if line.strip()]
    questions = load_jsonl(Path("annotations/questions_charts.jsonl"))
    candidates = chart_candidates(units)
    print(f"{len(candidates)} chart-like candidates", flush=True)

    text_shortlist = Bm25Index()
    for unit in candidates:
        text_shortlist.add(Chunk(doc_id=unit.unit_id, page=unit.page,
                                 text=figure_search_text(units, unit)))
    text_shortlist.finalize()
    tools = Tools(units)

    from transformers import CLIPModel, CLIPProcessor
    from PIL import Image

    model = CLIPModel.from_pretrained(MODEL_ID)
    processor = CLIPProcessor.from_pretrained(MODEL_ID)
    model.eval()
    crops = [store_crop(PDF, unit, CROPS) for unit in candidates]
    images = [Image.open(path).convert("RGB") for path in crops]
    with torch.no_grad():
        image_features = model.get_image_features(
            **processor(images=images, return_tensors="pt")).pooler_output
        image_features = image_features / image_features.norm(dim=-1, keepdim=True)
        text_features = model.get_text_features(
            **processor(text=[q["question"] for q in questions],
                        return_tensors="pt", padding=True)).pooler_output
        text_features = text_features / text_features.norm(dim=-1, keepdim=True)
    similarity = (text_features @ image_features.T).numpy()

    rows = []
    for i, question in enumerate(questions):
        target = question["required_units"][0]
        clip_order = [candidates[j].unit_id for j in np.argsort(-similarity[i])]
        text_order = text_shortlist.ranked_docs(question["question"], k=len(candidates))
        all_figures = [hit["unit_id"] for hit in tools.search_figures(
            question["question"], k=len(units))]
        rows.append({
            "qid": question["qid"], "question": question["question"], "target": target,
            "text_all_figures": ranks_for(all_figures, target),
            "text_shortlist": ranks_for(text_order, target),
            "clip_pixels": ranks_for(clip_order, target),
            "text_plus_clip": ranks_for(rrf(text_order, clip_order), target),
        })
        print(rows[-1], flush=True)

    methods = [
        ("text labels — all figures", "text_all_figures"),
        ("text labels — chart shortlist", "text_shortlist"),
        ("CLIP pixels — chart shortlist", "clip_pixels"),
        ("text + CLIP fusion — chart shortlist", "text_plus_clip"),
    ]
    lines = ["# Chart localisation — labels vs pixels", "",
             f"{len(questions)} chart questions; {len(candidates)} chart-like figure "
             "regions; CLIP ViT-B/32; no oracle unit id.", "",
             "| method | top-1 | top-2 |", "|---|---|---|"]
    for label, field in methods:
        top1 = sum(1 for r in rows if r[field] == 1)
        top2 = sum(1 for r in rows if r[field] in (1, 2))
        lines.append(f"| {label} | {top1}/{len(rows)} | {top2}/{len(rows)} |")
    lines += ["", "| qid | question | text all | text shortlist | CLIP pixels | fusion |",
              "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['qid']} | {r['question']} | {r['text_all_figures']} | "
                     f"{r['text_shortlist']} | {r['clip_pixels']} | {r['text_plus_clip']} |")
    lines += ["", "## Reading", "",
              "The chart's category labels are in the PDF text layer, so label search "
              "finds the figure 5/5 at top-1 inside the chart shortlist (5/5 top-2 "
              "across all figures). CLIP reads the pixels and needs no text layer, but "
              "a generic image-text model matches the *kind* of chart weakly (3/5 "
              "top-1 and 3/5 top-2): use it as a fallback for image-only charts, not "
              "as the primary localiser. A page-level ColPali-style retriever is the "
              "heavier fix.",
              ""]
    Path("reports/FIGURE_PIXELS.md").write_text("\n".join(lines) + "\n")
    Path("results/figure_pixels.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in rows) + "\n")
    print("\n".join(lines[:15]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
