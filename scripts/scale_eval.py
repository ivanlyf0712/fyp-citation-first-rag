#!/usr/bin/env python3
"""Retrieval on the merged corpus: does the right unit survive a large haystack?

BM25 + bge-small over every unit of the English filings, value-R@5 on the Bohai
question sets (whose required units are inside the haystack).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import rrf_fuse, value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.retrieve import Bm25Index, Chunk  # noqa: E402
from finrag.vectors import _model  # noqa: E402

ENGLISH = {"bohai_bank_annual_2024.pdf", "bochk_annual_2024.pdf",
           "mtr_annual_2024.pdf", "cmb_annual_2024.pdf", "hsbc_annual_2024.pdf"}
SETS = {
    "label-derived": "annotations/questions.jsonl",
    "concept": "annotations/questions_blind.jsonl",
    "paraphrase A": "annotations/questions_paraphrase2.jsonl",
    "paraphrase B": "annotations/questions_paraphrase3.jsonl",
}


def main() -> int:
    units = [u for u in load_jsonl(Path("annotations/corpus/all_units.jsonl"))
             if u.get("doc") in ENGLISH]
    print(f"{len(units):,} units in the English merged corpus", flush=True)

    bm25 = Bm25Index()
    for u in units:
        bm25.add(Chunk(doc_id=u["unit_id"], page=u["page"],
                       text=f"{u['quote']} {u.get('channel','')}"))
    bm25.finalize()
    print("encoding…", flush=True)
    matrix = _model("BAAI/bge-small-en-v1.5").encode(
        [f"{u['quote']} {u.get('channel','')}" for u in units], batch_size=64,
        normalize_embeddings=True, convert_to_numpy=True,
        show_progress_bar=False).astype(np.float32)
    by_id = {u["unit_id"]: u for u in units}
    ids = [u["unit_id"] for u in units]

    lines = ["# Scale — retrieval on the merged English corpus", "",
             f"{len(units):,} units across {len(ENGLISH)} filings.", "",
             "| set | n | BM25 value-R@5 | dense value-R@5 | RRF value-R@5 |",
             "|---|---|---|---|---|"]
    for name, path in SETS.items():
        questions = [q for q in load_jsonl(Path(path)) if q.get("gold_value") is not None]
        qvec = _model("BAAI/bge-small-en-v1.5").encode(
            [q["question"] for q in questions], normalize_embeddings=True,
            convert_to_numpy=True).astype(np.float32)
        hits = {"bm25": 0, "dense": 0, "rrf": 0}
        for i, q in enumerate(questions):
            bm = bm25.ranked_docs(q["question"], k=len(units))
            dense_order = [ids[j] for j in np.argsort(-(matrix @ qvec[i]))]
            fused = rrf_fuse([bm, dense_order])
            for key, ranking in (("bm25", bm), ("dense", dense_order), ("rrf", fused)):
                if any(value_matches(n, q["gold_value"])
                       for uid in ranking[:5]
                       for n in (by_id.get(uid, {}).get("numbers") or [])):
                    hits[key] += 1
        n = len(questions)
        lines.append(f"| {name} | {n} | {hits['bm25']/n:.2f} | "
                     f"{hits['dense']/n:.2f} | {hits['rrf']/n:.2f} |")
    Path("reports/SCALE.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
