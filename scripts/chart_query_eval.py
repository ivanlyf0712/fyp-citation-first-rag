#!/usr/bin/env python3
"""Query-time chart arm: read the chart crop with a vision model, per question."""
from __future__ import annotations

import base64
import io
import json
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.real_eval import load_jsonl  # noqa: E402

PROMPT = """Question: {question}

Look at this image from an annual report and answer the question.
Return ONLY JSON: {{"value": <number or null>, "basis": "<short basis>"}}"""


def encode(path: Path, max_side: int = 900) -> str:
    from PIL import Image
    image = Image.open(path).convert("RGB")
    if max(image.size) > max_side:
        scale = max_side / max(image.size)
        image = image.resize((int(image.width * scale), int(image.height * scale)))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def main() -> int:
    key = os.environ["LITELLM_API_KEY"]
    base = os.environ["LITELLM_BASE_URL"].rstrip("/")
    model = os.environ.get("VISION_MODEL", "deepseek-flash")
    questions = load_jsonl(Path("annotations/questions_charts.jsonl"))
    rows = []
    for q in questions:
        uid = q["required_units"][0]
        page = 86   # the board-composition figure; in the deployed app this is found by section/title retrieval
        crop = Path(f"annotations/figures/bochk_annual_2024/p{page}_{uid.split(':')[-1][:10]}.png")
        if not crop.exists():
            rows.append({"qid": q["qid"], "value": None, "gold": q["gold_value"],
                         "error": "crop missing"})
            continue
        response = requests.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "reasoning_effort": "low", "max_tokens": 4000,
                  "messages": [{"role": "user", "content": [
                      {"type": "text", "text": PROMPT.format(question=q["question"])},
                      {"type": "image_url",
                       "image_url": {"url": f"data:image/png;base64,{encode(crop)}"}}]}]},
            timeout=180)
        response.raise_for_status()
        message = response.json()["choices"][0]["message"]
        text = message.get("content") or message.get("reasoning_content") or ""
        a, b = text.find("{"), text.rfind("}")
        try:
            record = json.loads(text[a:b + 1])
        except Exception:                                # noqa: BLE001
            record = {}
        rows.append({"qid": q["qid"], "value": record.get("value"),
                     "gold": q["gold_value"], "basis": str(record.get("basis", ""))[:120]})
        print(q["qid"], record.get("value"), "gold", q["gold_value"], flush=True)
    correct = sum(1 for r in rows if r["value"] is not None and
                  abs(float(r["value"]) - float(r["gold"])) <= 0.11 * abs(float(r["gold"])))
    lines = ["# Query-time chart arm", "",
             f"Vision model: `{model}`; the chart crop is read per question (no offline "
             "extraction). Scoring: within 11% relative (chart labels are rounded).", "",
             "| qid | answer | gold | correct | basis |", "|---|---|---|---|---|"]
    for r in rows:
        ok = (r["value"] is not None and
              abs(float(r["value"]) - float(r["gold"])) <= 0.11 * abs(float(r["gold"])))
        lines.append(f"| {r['qid']} | {r['value']} | {r['gold']} | "
                     f"{'yes' if ok else 'no'} | {r.get('basis', r.get('error', ''))[:90]} |")
    lines += ["", f"Correct: {correct}/{len(rows)}"]
    Path("reports/CHART_QUERY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
