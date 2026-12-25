#!/usr/bin/env python3
"""Fine-tune the cross-encoder on the annotated question→row pairs.

The LLM is the selector and we cannot change its weights; the reranker we can.
Training data: 45 questions from the label-derived and concept sets, one positive
row each, three retrieved negatives each. Test: the paraphrase sets, never seen
in training.

If a fine-tuned reranker's top-1 row is often the gold row, then **selection** is
a learnable signal from ~50 examples, not an LLM-only skill.
"""
from __future__ import annotations

import random
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import Tools, rrf_fuse, value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import UnitIndex  # noqa: E402

TRAIN = ["annotations/questions.jsonl", "annotations/questions_blind.jsonl"]
TEST = {"paraphrase A": "annotations/questions_paraphrase2.jsonl",
        "paraphrase B": "annotations/questions_paraphrase3.jsonl"}


def main() -> int:
    from sentence_transformers import CrossEncoder, InputExample

    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    units = [SimpleNamespace(**u) for u in raw]
    npz = sorted(Path("annotations/vectors").rglob("*.npz"),
                 key=lambda p: p.stat().st_mtime)
    tools = Tools(units, vector_index=UnitIndex.load(npz[-1]) if npz else None)

    def candidates(question: str, k: int = 20) -> list[str]:
        bm = [u for u in tools._bm25.ranked_docs(question, k=50) if u in tools._by_id]
        dense = [uid for uid, _s in tools.vector_index.search(question, k=50)
                 if uid in tools._by_id] if tools.vector_index else []
        return (rrf_fuse([bm, dense]) or bm)[:k]

    base_model = CrossEncoder("BAAI/bge-reranker-base", device="cpu")
    examples = []
    for path in TRAIN:
        for q in load_jsonl(Path(path)):
            if not (q.get("required_units") and q.get("gold_value") is not None):
                continue
            pos = q["required_units"][0]
            cand = candidates(q["question"])
            if pos not in cand:
                cand.append(pos)
            negs = [c for c in cand if c != pos][:3]
            examples.append(InputExample(texts=[q["question"], tools._by_id[pos].quote], label=1.0))
            for neg in negs:
                examples.append(InputExample(texts=[q["question"], tools._by_id[neg].quote], label=0.0))
    print(f"{len(examples)} training pairs")
    random.seed(0)
    random.shuffle(examples)

    model = CrossEncoder("BAAI/bge-reranker-base", num_labels=1, device="cpu")
    import torch

    optimizer = torch.optim.AdamW(model.model.parameters(), lr=2e-5)
    loss_fn = torch.nn.BCEWithLogitsLoss()
    tokenizer = model.tokenizer
    for epoch in range(2):
        random.shuffle(examples)
        for start in range(0, len(examples), 8):
            batch = examples[start:start + 8]
            qs = [e.texts[0] for e in batch]
            ps = [e.texts[1] for e in batch]
            labels = torch.tensor([e.label for e in batch], dtype=torch.float32)
            enc = tokenizer(qs, ps, padding=True, truncation=True, max_length=512,
                            return_tensors="pt")
            logits = model.model(**enc).logits.squeeze(-1).float()
            loss = loss_fn(logits, labels)
            optimizer.zero_grad(); loss.backward(); optimizer.step()
        print(f"epoch {epoch+1}: loss {loss.item():.4f}", flush=True)

    def top1(question: str, use_ft: bool) -> tuple[str | None, float | None]:
        cand = candidates(question, k=12)
        pairs = [(question, tools._by_id[c].quote) for c in cand]
        if use_ft:
            scores = model.predict(pairs)
        else:
            scores = base_model.predict(pairs)
        best = cand[int(np.argmax(scores))]
        unit = tools._by_id[best]
        return best, (unit.numbers[0] if unit.numbers else None)

    lines = ["# Fine-tuned selector", "",
             f"{len(examples)} pairs (45 questions × 1 positive × 3 negatives), 2 epochs, "
             "bge-reranker-base. Test sets not seen in training.", "",
             "| set | n | base reranker top-1 | **fine-tuned top-1** |",
             "|---|---|---|---|"]
    for name, path in TEST.items():
        qs = [q for q in load_jsonl(Path(path)) if q.get("gold_value") is not None]
        base_hits = ft_hits = 0
        for q in qs:
            uid, value = top1(q["question"], use_ft=False)
            if value is not None and value_matches(value, q["gold_value"]):
                base_hits += 1
            uid, value = top1(q["question"], use_ft=True)
            if value is not None and value_matches(value, q["gold_value"]):
                ft_hits += 1
        n = len(qs)
        lines.append(f"| {name} | {n} | {base_hits/n:.2f} | **{ft_hits/n:.2f}** |")
    Path("RERANKER_FT.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
