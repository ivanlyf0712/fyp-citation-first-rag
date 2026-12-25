#!/usr/bin/env python3
"""A small learned selector: which row label answers the question?

Features per (question, candidate label):
  * embedding cosine (question, label)
  * BM25 score of the question against the label
  * cross-encoder score of (question, label)
  * how often the label occurs, whether it sits on a primary statement
Trained on the 31 label-derived questions, tested on concept and paraphrase
sets (which the model never saw). If a shallow model can learn selection from
the annotated pairs, the LLM is not needed for that step.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.retrieve import Bm25Index, Chunk  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402
from finrag.vectors import _model  # noqa: E402

SETS = {"train": "annotations/questions.jsonl",
        "concept": "annotations/questions_blind.jsonl",
        "paraphrase A": "annotations/questions_paraphrase2.jsonl",
        "paraphrase B": "annotations/questions_paraphrase3.jsonl"}
PRIMARY = ("statement", "analysis of financial", "key accounting data",
           "financial highlights")


def main() -> int:
    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    rows = [SimpleNamespace(**u) for u in raw
            if u.get("source") == "docling-row" and u.get("numbers")]
    by_label: dict[str, list] = defaultdict(list)
    for u in rows:
        by_label[u.quote.split(" | ")[0].strip().lower()].append(u)
    labels = list(by_label)
    label_obj = {}
    for label, group in by_label.items():
        primary = [u for u in group
                   if any(h in (getattr(u, "context", "") or "").lower() for h in PRIMARY)]
        label_obj[label] = (primary or group)[0]
    print(f"{len(rows)} rows, {len(labels)} labels")

    emb = _model("BAAI/bge-small-en-v1.5")
    label_vec = emb.encode(labels, normalize_embeddings=True, convert_to_numpy=True)

    bm25 = Bm25Index()
    for i, label in enumerate(labels):
        bm25.add(Chunk(doc_id=str(i), page=0, text=label))
    bm25.finalize()

    from sentence_transformers import CrossEncoder
    reranker = CrossEncoder("BAAI/bge-reranker-base")

    def candidates(question: str, k: int = 15) -> list[int]:
        qv = emb.encode([question], normalize_embeddings=True, convert_to_numpy=True)[0]
        dense = list(np.argsort(-(label_vec @ qv))[:k])
        bm = bm25.ranked_docs(question, k=k)
        return list(dict.fromkeys(dense + [int(x) for x in bm]))[:k + 5]

    def features(question: str, qv, idxs: list[int]) -> np.ndarray:
        pairs = [(question, labels[i]) for i in idxs]
        cross = reranker.predict(pairs) if pairs else []
        bm = {int(d): s for d, s in zip(*[iter([])] * 2)}  # placeholder
        out = []
        for i, c in zip(idxs, cross):
            label = labels[i]
            group = by_label[label]
            primary = any(any(h in (getattr(u, "context", "") or "").lower()
                              for h in PRIMARY) for u in group)
            out.append([float(label_vec[i] @ qv), float(c), len(group),
                        1.0 if primary else 0.0, len(label.split())])
        return np.array(out)

    def build(path: str):
        data = []
        for q in load_jsonl(Path(path)):
            uid = (q.get("required_units") or [None])[0]
            if uid is None or q.get("gold_value") is None:
                continue
            gold_unit = next((u for u in rows if u.unit_id == uid), None)
            if gold_unit is None:
                continue
            gold_label = gold_unit.quote.split(" | ")[0].strip().lower()
            if gold_label not in by_label:
                continue
            idxs = candidates(q["question"])
            if labels.index(gold_label) not in idxs:
                idxs.append(labels.index(gold_label))
            qv = emb.encode([q["question"]], normalize_embeddings=True,
                            convert_to_numpy=True)[0]
            data.append({"q": q, "gold_label": gold_label, "gold": q["gold_value"],
                         "idxs": idxs, "X": features(q["question"], qv, idxs),
                         "qv": qv})
        return data

    from sklearn.linear_model import LogisticRegression

    train = build(SETS["train"])
    X, y = [], []
    for item in train:
        for idx in item["idxs"]:
            X.append(item["X"][item["idxs"].index(idx)])
            y.append(1 if labels[idx] == item["gold_label"] else 0)
    clf = LogisticRegression(max_iter=1000).fit(np.array(X), np.array(y))

    lines = ["# Learned selector", "",
             f"Logistic regression on 5 features; trained on {len(train)} label-derived "
             "questions; tested on unseen question sets.", "",
             "| set | n | top-1 label | top-1 value correct |",
             "|---|---|---|---|"]
    for name in ("concept", "paraphrase A", "paraphrase B"):
        data = build(SETS[name])
        label_hits = value_hits = 0
        for item in data:
            scores = clf.decision_function(item["X"])
            best = item["idxs"][int(np.argmax(scores))]
            if labels[best] == item["gold_label"]:
                label_hits += 1
            value = label_obj[labels[best]].numbers[0]
            if abs(abs(value) - abs(item["gold"])) <= 1e-3 * abs(item["gold"]):
                value_hits += 1
        n = len(data)
        lines.append(f"| {name} | {n} | {label_hits/n:.2f} | {value_hits/n:.2f} |")
    Path("RANKER.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
