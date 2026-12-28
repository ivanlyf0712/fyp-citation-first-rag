"""Read a chart crop with the vision model (used by the app on demand)."""
from __future__ import annotations

import base64
import io
import json
import os

import requests

PROMPT = (
    'Return ONLY JSON: {"kind": "bar|line|pie|donut|area|scatter|photo|logo|unreadable", '
    '"title": "...", "values": [{"label": "<panel>: <category>", "value": <number>}]} '
    "listing every value you can read. No explanation."
)


def read_chart_image(image, api_key: str, base_url: str | None = None,
                     model: str | None = None) -> dict:
    """image: PIL.Image or bytes. Returns the parsed JSON record."""
    if not isinstance(image, (bytes, bytearray)):
        buffer = io.BytesIO()
        image.convert("RGB").save(buffer, format="PNG")
        data = buffer.getvalue()
    else:
        data = bytes(image)
    b64 = base64.b64encode(data).decode()
    url = (base_url or os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")).rstrip("/")
    response = requests.post(
        f"{url}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={"model": model or os.environ.get("VISION_MODEL", "deepseek-flash"),
              "reasoning_effort": "low", "max_tokens": 4000,
              "messages": [{"role": "user", "content": [
                  {"type": "text", "text": PROMPT},
                  {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}]}]},
        timeout=180)
    response.raise_for_status()
    message = response.json()["choices"][0]["message"]
    text = message.get("content") or message.get("reasoning_content") or ""
    start, end = text.find("{"), text.rfind("}")
    try:
        return json.loads(text[start:end + 1])
    except Exception:                                    # noqa: BLE001
        return {}
