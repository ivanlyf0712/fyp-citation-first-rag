"""Read a chart crop with the vision model (used by the app on demand)."""
from __future__ import annotations

import base64
import io
import json
import os
from pathlib import Path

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


def unit_vision(pdf_dir: Path, api_key: str | None = None,
                base_url: str | None = None, model: str | None = None,
                local: bool = False, dpi: int = 140):
    """Return the ``Tools`` vision callback for a unit.

    The callback crops the unit's bbox straight from its PDF page and reads the
    pixels. ``local=True`` uses the on-machine Qwen reader; otherwise the
    gateway reader is used with ``api_key``.
    """
    from .ui import crop_region

    reader = None
    if local:
        from .local_vision import LocalVision
        reader = LocalVision()

    def read(unit) -> dict:
        path = Path(pdf_dir) / unit.doc
        image = crop_region(path.parent, path.name, unit.page, unit.bbox,
                            dpi=dpi, pad=0)
        if reader is not None:
            return reader.ask(image, PROMPT)
        return read_chart_image(image, api_key or "", base_url, model)

    return read
