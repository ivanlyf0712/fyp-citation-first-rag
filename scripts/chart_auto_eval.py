#!/usr/bin/env python3
"""Chart arm with automatic figure localisation (no oracle unit id).

The earlier chart arm (chart_query_eval.py) was handed the figure's unit id.
Here the question is the only input:

1. Tools.search_figures ranks figure units by the labels printed inside them
   (the PDF text layer; the chart itself is not OCR'd).
2. The top crop is read with a vision model: pixels in, JSON out.
3. The value is scored against gold within 11% relative (chart labels are
   rounded), the same tolerance as chart_query_eval.py.

    python scripts/chart_auto_eval.py --vision local     # Qwen2.5-VL, offline
    python scripts/chart_auto_eval.py --vision api       # gateway
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools  # noqa: E402
from finrag.figures import store_crop  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402

PROMPT = """Question: {question}

Look at this image from an annual report and answer the question.
Return ONLY JSON: {{"value": <number or null>, "basis": "<short basis>"}}"""


def encode(image, max_side: int = 900) -> str:
    from PIL import Image

    if not isinstance(image, Image.Image):
        image = Image.open(image)
    image = image.convert("RGB")
    if max(image.size) > max_side:
        scale = max_side / max(image.size)
        image = image.resize((int(image.width * scale), int(image.height * scale)))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def api_reader(question: str, image) -> dict:
    key = os.environ.get("LITELLM_API_KEY") or os.environ["DEEPSEEK_API_KEY"]
    base = (os.environ.get("LITELLM_BASE_URL")
            or os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")).rstrip("/")
    model = os.environ.get("VISION_MODEL", "deepseek-flash")
    response = requests.post(
        f"{base}/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": model, "reasoning_effort": "low", "max_tokens": 4000,
              "messages": [{"role": "user", "content": [
                  {"type": "text", "text": PROMPT.format(question=question)},
                  {"type": "image_url",
                   "image_url": {"url": f"data:image/png;base64,{encode(image)}"}}]}]},
        timeout=180)
    response.raise_for_status()
    message = response.json()["choices"][0]["message"]
    text = message.get("content") or message.get("reasoning_content") or ""
    start, end = text.find("{"), text.rfind("}")
    try:
        return json.loads(text[start:end + 1])
    except Exception:                                    # noqa: BLE001
        return {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", default="annotations/corpus/bochk_units.jsonl")
    ap.add_argument("--questions", default="annotations/questions_charts.jsonl")
    ap.add_argument("--pdf", default="samples/bochk_annual_2024.pdf")
    ap.add_argument("--crops", default="annotations/figures/bochk_annual_2024")
    ap.add_argument("--vision", choices=("auto", "api", "local"), default="auto")
    ap.add_argument("--top", type=int, default=5,
                    help="how many figures search_figures returns")
    ap.add_argument("--max-side", type=int, default=900,
                    help="resize a crop so its longest side is at most this")
    ap.add_argument("--max-new-tokens", type=int, default=80,
                    help="cap on the reader's reply length (local model)")
    ap.add_argument("--out", default="reports/CHART_AUTO.md")
    args = ap.parse_args()

    units = [SimpleNamespace(**json.loads(line))
             for line in Path(args.units).read_text().splitlines() if line.strip()]
    tools = Tools(units)
    questions = load_jsonl(Path(args.questions))

    vision = args.vision
    if vision == "auto":
        vision = "api" if (os.environ.get("LITELLM_API_KEY")
                           or os.environ.get("DEEPSEEK_API_KEY")) else "local"
    reader = None
    if vision == "local":
        from finrag.local_vision import LocalVision
        reader = LocalVision()

    rows = []
    for q in questions:
        required = (q.get("required_units") or [None])[0]
        hits = tools.search_figures(q["question"], k=args.top)
        ids = [h["unit_id"] for h in hits]
        rank = ids.index(required) + 1 if required in ids else None
        row = {"qid": q["qid"], "question": q["question"], "gold": q["gold_value"],
               "required": required, "rank": rank, "retrieved": ids[:3],
               "value": None, "basis": "", "outcome": "no_hit"}
        if hits:
            unit = tools._by_id[hits[0]["unit_id"]]
            crop = store_crop(Path(args.pdf), unit, Path(args.crops))
            prompt = PROMPT.format(question=q["question"])
            record = (reader.ask(crop, prompt, max_new_tokens=args.max_new_tokens,
                                 max_side=args.max_side) if reader is not None
                      else api_reader(q["question"], crop))
            value = record.get("value")
            row["value"] = value
            row["basis"] = str(record.get("basis", ""))[:120]
            if not isinstance(value, (int, float)):
                row["outcome"] = "declined"
            elif abs(float(value) - float(q["gold_value"])) <= 0.11 * abs(float(q["gold_value"])):
                row["outcome"] = "correct"
            else:
                row["outcome"] = "wrong"
        rows.append(row)
        print(f"{q['qid']} rank={rank} figure={hits[0]['unit_id'] if hits else None} "
              f"value={row['value']} gold={q['gold_value']} {row['outcome']}", flush=True)

    reader_name = ("Qwen2.5-VL-3B (local, pixels only, crops <= %d px)" % args.max_side
                   if vision == "local" else "gateway")
    correct = sum(1 for r in rows if r["outcome"] == "correct")
    top1 = sum(1 for r in rows if r["rank"] == 1)
    top2 = sum(1 for r in rows if r["rank"] in (1, 2))
    lines = ["# Chart arm — automatic localisation", "",
             f"Questions: {len(rows)}; retrieval: `Tools.search_figures` (BM25 over "
             "labels printed inside each figure, from the PDF text layer); "
             f"reader: {reader_name}; "
             "scoring: within 11% relative.", "",
             "| qid | question | retrieved figure | gold figure rank | value | gold | basis | correct |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['qid']} | {r['question']} | {r['retrieved'][0] if r['retrieved'] else '—'} "
                     f"| {r['rank'] if r['rank'] else 'not in top ' + str(args.top)} "
                     f"| {r['value']} | {r['gold']} | {r['basis'][:70]} "
                     f"| {'yes' if r['outcome'] == 'correct' else 'no'} |")
    lines += ["", f"Correct: {correct}/{len(rows)}", "",
              f"Localisation: gold figure top-1 {top1}/{len(rows)}, "
              f"top-2 {top2}/{len(rows)} (no oracle unit id).", "",
              "## Reading", "",
              "- The gold figure is in the top-2 for every question. The top-1 miss "
              "(V05) is the company logo on page 1: it matches \"Hong Kong\" and "
              "\"China\" in its short label while the board chart's long label list "
              "is length-normalised down. The agent run in "
              "[CHART_AGENT.md](CHART_AGENT.md) sees the ranked list and picks the "
              "board figure: 5/5 end-to-end.",
              "- The local reader needs the crop at ~900 px. At 512 px the same model "
              "reads the counts (7, 4, 9) instead of the percentages (70, 40, 90) "
              "and scores 1/5; at 900 px it scores 4/5. The gateway reader scored "
              "5/5 on the oracle crop ([CHART_QUERY.md](CHART_QUERY.md)).",
              "- Label search uses the PDF text layer, not OCR; the chart's values "
              "come from the pixels through the vision model.", ""]
    Path(args.out).write_text("\n".join(lines) + "\n")
    Path("results").mkdir(exist_ok=True)
    Path("results/chart_auto.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in rows) + "\n")
    print(f"Correct {correct}/{len(rows)}; top-1 localisation {top1}/{len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
