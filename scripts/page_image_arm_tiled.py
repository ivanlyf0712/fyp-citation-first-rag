#!/usr/bin/env python3
"""Page-image arm with the tiled CLIP retriever (celiling 35/65 at top-2)."""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pymupdf
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import answer_numbers, value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402

PDF = Path("samples/bohai_bank_annual_2024.pdf")
CACHE = Path("annotations/clip_tiles_3x3_150.npz")
PROMPT = """These are two page images from an annual report, in order.
Answer the question using only these pages.
Reply with ONLY JSON: {{"answer": "one short sentence containing the figure", "page": 1}}
If the pages do not contain the figure, reply {{"answer": "", "page": null}}.

Question: {question}"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default="annotations/questions_bohai_65_v5.jsonl")
    ap.add_argument("--k", type=int, default=2)
    ap.add_argument("--grid", default="3x3")
    args = ap.parse_args()

    import torch
    from PIL import Image
    from transformers import CLIPModel, CLIPProcessor

    questions = load_jsonl(Path(args.questions))
    model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
    processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
    model.eval()
    if CACHE.exists():
        tile_vecs = np.load(CACHE)["vecs"]
        print("tiles from cache", tile_vecs.shape, flush=True)
    else:
        rows, cols = (int(x) for x in args.grid.split("x"))
        all_tiles = []
        with pymupdf.open(PDF) as doc:
            for i, page in enumerate(doc, start=1):
                pix = page.get_pixmap(dpi=150)
                image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                width, height = image.size
                tiles = [image.crop((c * width // cols, r * height // rows,
                                     (c + 1) * width // cols, (r + 1) * height // rows))
                         for r in range(rows) for c in range(cols)]
                with torch.no_grad():
                    feats = model.get_image_features(
                        **processor(images=tiles, return_tensors="pt")).pooler_output
                all_tiles.append((feats / feats.norm(dim=-1, keepdim=True)).numpy())
                if i % 25 == 0:
                    print(f"encoded page {i}", flush=True)
        tile_vecs = np.stack(all_tiles)          # pages x tiles x dim
        np.savez(CACHE, vecs=tile_vecs)
        print("tiles computed", tile_vecs.shape, flush=True)

    with torch.no_grad():
        q_in = processor(text=[q["question"] for q in questions],
                         return_tensors="pt", padding=True)
        qv = model.get_text_features(**q_in).pooler_output
        qv = (qv / qv.norm(dim=-1, keepdim=True)).numpy()

    key = os.environ["DEEPSEEK_API_KEY"]
    base = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")

    def render(page_no: int) -> bytes:
        with pymupdf.open(PDF) as doc:
            pix = doc[page_no - 1].get_pixmap(dpi=80)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        if max(image.size) > 700:
            scale = 700 / max(image.size)
            image = image.resize((int(image.width * scale), int(image.height * scale)))
        buf = io.BytesIO()
        image.save(buf, format="JPEG", quality=75)
        return buf.getvalue()

    rows = []
    for i, q in enumerate(questions, start=1):
        scores = (tile_vecs @ qv[i - 1]).max(axis=-1)
        top = [int(p) + 1 for p in np.argsort(-scores)[:args.k]]
        content = [{"type": "text", "text": PROMPT.format(question=q["question"])}]
        for page in top:
            b64 = base64.b64encode(render(page)).decode()
            content.append({"type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})
        response = None
        for attempt in range(3):
            try:
                response = requests.post(
                    f"{base}/chat/completions",
                    headers={"Authorization": f"Bearer {key}"},
                    json={"model": os.environ.get("VISION_MODEL", "deepseek-flash"),
                          "reasoning_effort": "low", "max_tokens": 1200,
                          "messages": [{"role": "user", "content": content}]},
                    timeout=90)
                response.raise_for_status()
                break
            except Exception:                              # noqa: BLE001
                time.sleep(3 * (attempt + 1))
        answer, outcome = "", "declined"
        if response is not None:
            try:
                body = response.json()
                choices = body.get("choices") if isinstance(body, dict) else None
                msg = (choices[0] or {}).get("message") if choices else {}
                text = (msg or {}).get("content") or (msg or {}).get("reasoning_content") or ""
                a, b = text.find("{"), text.rfind("}")
                rec = json.loads(text[a:b + 1]) if 0 <= a < b else {}
                answer = str(rec.get("answer", ""))
                nums = answer_numbers(answer)
                if nums:
                    outcome = ("correct" if any(value_matches(n, q["gold_value"])
                                                for n in nums) else "wrong")
            except Exception:                              # noqa: BLE001
                pass
        rows.append({"qid": q["qid"], "set": q["set"], "pages": top,
                     "answer": answer[:200], "outcome": outcome})
        print(f"[{i}/{len(questions)}] {q['qid']} pages={top} {outcome}", flush=True)

    c = Counter(r["outcome"] for r in rows)
    lines = ["# Page-image arm — tiled CLIP retrieval (3x3, 150 dpi)", "",
             f"top-{args.k} pages by tiled CLIP, vision reading, {len(rows)} questions.", "",
             "| outcome | count |", "|---|---|"]
    for k in ("correct", "wrong", "declined"):
        lines.append(f"| {k} | {c.get(k, 0)} |")
    lines += ["", "| qid | pages | outcome | answer |", "|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['qid']} | {r['pages']} | {r['outcome']} | "
                     f"{r['answer'][:70].replace('|', '/')} |")
    Path("reports/PAGE_IMAGE_ARM_TILED.md").write_text("\n".join(lines) + "\n")
    Path("results/page_image_arm_tiled.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n")
    print(c)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
