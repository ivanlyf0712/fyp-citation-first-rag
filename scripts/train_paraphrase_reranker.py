#!/usr/bin/env python3
"""Fine-tune the reranker on the generated paraphrase training pairs."""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import pymupdf  # noqa: F401  (kept for parity with other scripts)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.real_eval import load_jsonl  # noqa: E402


def main() -> int:
    from sentence_transformers import CrossEncoder
    import torch

    rows = load_jsonl(Path("annotations/paraphrase_train.jsonl"))
    # quotes for the required units come from the merged corpus
    wanted = {q["required_units"][0] for q in rows}
    quotes = {}
    by_doc = {}
    for u in load_jsonl(Path("annotations/corpus/all_units.jsonl")):
        if getattr(u, "get", None) and u.get("source") != "docling-row":
            continue
        if not u.get("numbers"):
            continue
        if u["unit_id"] in wanted:
            quotes[u["unit_id"]] = u["quote"]
        by_doc.setdefault(u["doc"], []).append((u["unit_id"], u["quote"]))
    print(f"{len(quotes)} gold quotes, {len(by_doc)} docs", flush=True)

    random.seed(3)
    examples = []
    for q in rows:
        gold = quotes.get(q["required_units"][0])
        if not gold:
            continue
        pool = by_doc.get(q["doc"]) or []
        negs = []
        for uid, text in pool:
            if uid != q["required_units"][0] and text != gold:
                negs.append(text)
        random.shuffle(negs)
        negs = negs[:2]
        for p in q["paraphrases"]:
            examples.append((p, gold, 1.0))
            for n in negs:
                examples.append((p, n, 0.0))
    print(f"{len(examples)} training pairs", flush=True)

    model = CrossEncoder("BAAI/bge-reranker-base", num_labels=1, device="mps")
    tokenizer = model.tokenizer
    opt = torch.optim.AdamW(model.model.parameters(), lr=2e-5)
    loss_fn = torch.nn.BCEWithLogitsLoss()
    batch_size = 8
    for epoch in range(1):
        random.shuffle(examples)
        for start in range(0, len(examples), batch_size):
            batch = examples[start:start + batch_size]
            qs = [b[0] for b in batch]
            ps = [b[1] for b in batch]
            labels = torch.tensor([b[2] for b in batch], dtype=torch.float32)
            enc = tokenizer(qs, ps, padding=True, truncation=True, max_length=384,
                            return_tensors="pt").to(model.device)
            logits = model.model(**enc).logits.squeeze(-1).float()
            loss_fn(logits, labels.to(model.device)).backward()
            opt.step()
            opt.zero_grad()
        print(f"epoch {epoch+1}: loss {loss_fn(logits, labels.to(model.device)).item():.4f}", flush=True)
    model.save("models/reranker-paraphrase")
    print("saved models/reranker-paraphrase")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
