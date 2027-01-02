#!/usr/bin/env python3
"""Entity scope at document level: naming the company restores retrieval?

On the merged corpus the same questions collapse because five banks answer to
the same labels. Adding the company name to the question is the entity obligation.
BM25 only (fast, no embedding).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import value_matches  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.retrieve import Bm25Index, Chunk  # noqa: E402

ENGLISH = {"bohai_bank_annual_2024.pdf", "bochk_annual_2024.pdf",
           "mtr_annual_2024.pdf", "cmb_annual_2024.pdf", "hsbc_annual_2024.pdf"}


def main() -> int:
    units = [u for u in load_jsonl(Path("annotations/corpus/all_units.jsonl"))
             if u.get("doc") in ENGLISH]
    bm25 = Bm25Index()
    for u in units:
        bm25.add(Chunk(doc_id=u["unit_id"], page=u["page"],
                       text=f"{u['quote']} {u.get('channel','')}"))
    bm25.finalize()
    by_id = {u["unit_id"]: u for u in units}
    questions = [q for q in load_jsonl(Path("annotations/questions.jsonl"))
                 if q.get("gold_value") is not None]

    def run(prefix: str):
        hits = doc_hits = 0
        for q in questions:
            text = (prefix + q["question"]).strip()
            ranked = bm25.ranked_docs(text, k=5)
            same_doc = sum(1 for uid in ranked
                           if by_id[uid]["doc"] == "bohai_bank_annual_2024.pdf")
            doc_hits += same_doc / 5 if ranked else 0
            if any(value_matches(n, q["gold_value"])
                   for uid in ranked
                   for n in (by_id[uid].get("numbers") or [])):
                hits += 1
        return doc_hits / len(questions), hits / len(questions)

    plain_doc, plain_val = run("")
    named_doc, named_val = run("Bohai Bank ")

    # the deterministic version of the obligation: restrict the index to the
    # filing the question is about (as the bench does when a document is opened)
    bm25_only = Bm25Index()
    for u in units:
        if u["doc"] == "bohai_bank_annual_2024.pdf":
            bm25_only.add(Chunk(doc_id=u["unit_id"], page=u["page"],
                                text=f"{u['quote']} {u.get('channel','')}"))
    bm25_only.finalize()
    filtered_val = 0
    for q in questions:
        ranked = bm25_only.ranked_docs(q["question"], k=5)
        if any(value_matches(n, q["gold_value"]) for uid in ranked
               for n in (by_id[uid].get("numbers") or [])):
            filtered_val += 1
    filtered_val /= len(questions)
    lines = ["# Entity scope on the merged corpus", "",
             "BM25 only, five English filings, 31 label-derived Bohai questions.", "",
             "| variant | top-5 rows from the right filing | value-R@5 |",
             "|---|---|---|",
             f"| question as written | {plain_doc:.2f} | {plain_val:.2f} |",
             f"| with company name | {named_doc:.2f} | {named_val:.2f} |",
             f"| filtered to the right filing | 1.00 | {filtered_val:.2f} |",
             "", "The corpus is a mixed bag of bank and non-bank filings; without an "
             "entity the retriever has no reason to prefer Bohai's row."]
    Path("reports/ENTITY_SCOPE.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
