#!/usr/bin/env python3
"""Page-image arm: CLIP retrieves pages; the vision model reads them.

Unlike the text baseline (same pages, text layer), the model gets the rendered
page images only. Tests the "multimodal" arm the progress report asked for.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import time
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pymupdf
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import answer_numbers, value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402

PDF = Path("samples/bohai_bank_annual_2024.pdf")
CACHE = Path("annotations/clip_pages.npz")
PROMPT = """These are three page images from an annual report, in order (page 1, 2, 3).
Answer the question using only these pages.
Reply with ONLY JSON: {{"answer": "one short sentence containing the figure", "page": 1}}
If the pages do not contain the figure, reply {{"answer": "", "page": null}}.

Question: {question}"""


def render(page_no: int, dpi: int = 80, max_side: int = 700) -> bytes:
    from PIL import Image
    with pymupdf.open(PDF) as doc:
        pix = doc[page_no - 1].get_pixmap(dpi=dpi)
        image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    if max(image.size) > max_side:
        scale = max_side / max(image.size)
        image = image.resize((int(image.width * scale), int(image.height * scale)))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=75)
    return buffer.getvalue()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--k", type=int, default=2)
    ap.add_argument("--dpi", type=int, default=80)
    ap.add_argument("--questions", default="annotations/questions_bohai_65_v5.jsonl")
    args = ap.parse_args()

    import torch
    from transformers import CLIPModel, CLIPProcessor

    model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
    processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
    data = np.load(CACHE, allow_pickle=True)
    page_vecs, texts = data["vecs"], list(data["texts"])
    questions = load_jsonl(Path(args.questions))
    if args.limit:
        questions = questions[:args.limit]

    key = os.environ["DEEPSEEK_API_KEY"]
    base = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    model_name = os.environ.get("VISION_MODEL", "deepseek-flash")

    rows = []
    for i, q in enumerate(questions, start=1):
        with torch.no_grad():
            inp = processor(text=[q["question"]], return_tensors="pt", padding=True)
            qv = model.get_text_features(**inp).pooler_output.numpy()[0]
            qv = qv / np.linalg.norm(qv)
        top = [int(p) + 1 for p in np.argsort(-(page_vecs @ qv))[:args.k]]
        content = [{"type": "text", "text": PROMPT.format(question=q["question"])}]
        for page in top:
            b64 = base64.b64encode(render(page, args.dpi)).decode()
            content.append({"type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{b64}"}})
        response = None
        for attempt in range(3):
            try:
                response = requests.post(
                    f"{base}/chat/completions",
                    headers={"Authorization": f"Bearer {key}"},
                    json={"model": model_name, "reasoning_effort": "low",
                          "max_tokens": 1200,
                          "messages": [{"role": "user", "content": content}]},
                    timeout=90)
                response.raise_for_status()
                break
            except Exception as exc:                      # noqa: BLE001
                print(f"retry {attempt+1} {q['qid']}: {type(exc).__name__}", flush=True)
                time.sleep(3 * (attempt + 1))
        if response is None:
            rows.append({"qid": q["qid"], "set": q["set"], "pages": top,
                         "answer": "", "outcome": "declined", "page": None})
            continue
        try:
            body = response.json()
        except Exception:                                 # noqa: BLE001
            body = None
        choices = body.get("choices") if isinstance(body, dict) else None
        if not choices:
            rows.append({"qid": q["qid"], "set": q["set"], "pages": top,
                         "answer": "", "outcome": "declined", "page": None})
            continue
        message = (choices[0] or {}).get("message") or {}
        text = message.get("content") or message.get("reasoning_content") or ""
        a, b = text.find("{"), text.rfind("}")
        try:
            record = json.loads(text[a:b + 1])
        except Exception:                                # noqa: BLE001
            record = {}
        answer = str(record.get("answer", ""))
        numbers = answer_numbers(answer)
        if not numbers:
            outcome = "declined"
        elif any(value_matches(n, q["gold_value"]) for n in numbers):
            outcome = "correct"
        else:
            outcome = "wrong"
        rows.append({"qid": q["qid"], "set": q["set"], "pages": top,
                     "answer": answer[:200], "outcome": outcome, "page": record.get("page")})
        print(f"[{i}/{len(questions)}] {q['qid']} pages={top} {outcome} "
              f"| {answer[:80]}", flush=True)

    counts = Counter(r["outcome"] for r in rows)
    lines = ["# Page-image arm (CLIP retrieval + vision reading)", "",
             f"Questions: {len(rows)} (bank v5); top-{args.k} pages by CLIP "
             f"(page images at {args.dpi} dpi); vision model `{model_name}`.", "",
             "| outcome | count |", "|---|---|"]
    for k in ("correct", "wrong", "declined"):
        lines.append(f"| {k} | {counts.get(k, 0)} |")
    lines += ["", f"accuracy: {counts.get('correct', 0)}/{len(rows)} = "
              f"{counts.get('correct', 0)/len(rows):.2f}", "",
              "| qid | set | pages | outcome | answer |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['qid']} | {r['set']} | {r['pages']} | {r['outcome']} | "
                     f"{r['answer'][:70].replace('|', '/')} |")
    Path("PAGE_IMAGE_ARM.md").write_text("\n".join(lines) + "\n")
    Path("results/page_image_arm.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n")
    print(counts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
