#!/usr/bin/env python3
"""Domain-adapt bge-small on generated questions from the other filings.

Training data is free: every numeric row of every English filing gives a
question "What was the <label>?" whose answer is that row. The model learns the
filing's vocabulary (labels, line items) without any Bohai question. Test: the
Bohai question sets, never seen.

    python scripts/adapt_embedder.py --docs 14 --epochs 1
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.vectors import _model  # noqa: E402

SETS = {"concept": "annotations/questions_blind.jsonl",
        "paraphrase A": "annotations/questions_paraphrase2.jsonl",
        "paraphrase B": "annotations/questions_paraphrase3.jsonl",
        "label-derived": "annotations/questions.jsonl"}
CJK = re.compile(r"[\u4e00-\u9fff]")


def evaluate(units, questions, embedder, label=""):
    quotes = [f"{u['quote']} {u.get('channel','')}" for u in units]
    matrix = embedder.encode(quotes, batch_size=64, normalize_embeddings=True,
                             convert_to_numpy=True, show_progress_bar=False)
    qvecs = embedder.encode([q["question"] for q in questions],
                            normalize_embeddings=True, convert_to_numpy=True)
    hits = 0
    for i, q in enumerate(questions):
        top = np.argsort(-(matrix @ qvecs[i]))[:5]
        if any(value_matches(n, q["gold_value"])
               for j in top for n in (units[j].get("numbers") or [])):
            hits += 1
    return hits / len(questions)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", type=int, default=14)
    ap.add_argument("--epochs", type=float, default=1.0)
    ap.add_argument("--per-doc", type=int, default=250)
    args = ap.parse_args()

    units = load_jsonl(Path("annotations/corpus/all_units.jsonl"))
    english = defaultdict(list)
    for u in units:
        if u.get("source") != "docling-row" or not u.get("numbers"):
            continue
        if CJK.search(u["quote"]):
            continue
        english[u["doc"]].append(u)
    train_docs = sorted(d for d in english if d != "bohai_bank_annual_2024.pdf")
    train_docs = train_docs[:args.docs]
    print(f"{len(english)} English filings; training on {len(train_docs)}", flush=True)

    pairs = []
    for doc in train_docs:
        for u in english[doc][:args.per_doc]:
            label = u["quote"].split(" | ")[0].strip()
            if not (3 <= len(label) <= 90) or not re.search(r"[A-Za-z]", label):
                continue
            pairs.append({"question": f"What was the {label}?", "quote": u["quote"]})
    print(f"{len(pairs)} training pairs", flush=True)

    from sentence_transformers import InputExample, SentenceTransformer, losses
    from torch.utils.data import DataLoader
    model = SentenceTransformer("BAAI/bge-small-en-v1.5", device="cpu")
    loader = DataLoader(
        [InputExample(texts=[p["question"], p["quote"]]) for p in pairs],
        shuffle=True, batch_size=16)
    loss = losses.MultipleNegativesRankingLoss(model)
    model.fit(train_objectives=[(loader, loss)], epochs=args.epochs,
              warmup_steps=20, show_progress_bar=False)
    model.save("models/bge-small-adapted")

    bohai = [u for u in units if u["doc"] == "bohai_bank_annual_2024.pdf"]
    lines = ["# Domain-adapted embedder", "",
             f"Trained on {len(pairs)} generated questions from {len(train_docs)} other "
             "English filings; Bohai questions never seen.", "",
             "| set | n | base dense value-R@5 | adapted dense value-R@5 |",
             "|---|---|---|---|"]
    base = _model("BAAI/bge-small-en-v1.5")
    for name, path in SETS.items():
        qs = [q for q in load_jsonl(Path(path)) if q.get("gold_value") is not None]
        b = evaluate(bohai, qs, base)
        a = evaluate(bohai, qs, model)
        lines.append(f"| {name} | {len(qs)} | {b:.2f} | {a:.2f} |")
    Path("reports/ADAPTED_EMBED.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
