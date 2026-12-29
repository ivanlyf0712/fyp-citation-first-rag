"""Read a chart crop with a local Qwen2.5-VL model (pixels, no API, no OCR).

The gateway reader in ``finrag.vision`` needs an API key. This is the offline
equivalent: the image is resized and sent to a local vision-language model,
which returns JSON parsed from its reply. It reads the pixels directly; no
text is extracted from the crop beforehand.
"""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT_MODEL = "Qwen/Qwen2.5-VL-3B-Instruct"


class LocalVision:
    """A lazy, CPU/MPS vision reader that answers a prompt about an image."""

    def __init__(self, model_id: str = DEFAULT_MODEL) -> None:
        import torch
        from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration

        self._torch = torch
        self._device = "mps" if torch.backends.mps.is_available() else "cpu"
        dtype = torch.bfloat16 if self._device == "mps" else torch.float32
        self._model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            model_id, torch_dtype=dtype, device_map=self._device)
        self._model.eval()
        self._processor = AutoProcessor.from_pretrained(model_id)

    def ask(self, image, prompt: str, max_new_tokens: int = 120,
            max_side: int = 700) -> dict:
        """image: PIL.Image or a path. Returns the JSON object in the reply."""
        from PIL import Image

        if isinstance(image, (str, Path)):
            image = Image.open(image)
        image = image.convert("RGB")
        if max(image.size) > max_side:
            scale = max_side / max(image.size)
            image = image.resize((int(image.width * scale), int(image.height * scale)))

        messages = [{"role": "user", "content": [
            {"type": "image", "image": image},
            {"type": "text", "text": prompt}]}]
        text = self._processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True)
        inputs = self._processor(text=[text], images=[image],
                                 return_tensors="pt").to(self._device)
        with self._torch.no_grad():
            output = self._model.generate(**inputs, max_new_tokens=max_new_tokens,
                                          do_sample=False)
        reply = self._processor.batch_decode(
            output[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]
        start, end = reply.find("{"), reply.rfind("}")
        if start == -1 or end == -1:
            return {}
        try:
            return json.loads(reply[start:end + 1])
        except json.JSONDecodeError:
            return {}
