#!/usr/bin/env python3
"""HyDE for line items: write the report's answer first, then look that label up.

For a question in casual words, the model writes the line item an annual report
would use ("Operating expenses") — the hypothetical answer. That label is then
matched against the filing's own row labels and the value read from the row.
No retrieval embedding is involved; this tests the vocabulary bridge alone.
"""
from __future__ import annotations

import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.agent_rag import value_matches  # noqa: E402
from finrag.llm import DeepSeekClient  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402

SETS = {"concept": "annotations/questions_blind.jsonl",
        "paraphrase A": "annotations/questions_paraphrase2.jsonl",
        "paraphrase B": "annotations/questions_paraphrase3.jsonl"}
PROMPT = """You are a financial analyst. Which line item of an annual report would
answer this question? Reply with the line-item name only, in the words a report
would use (for example: "Operating expenses", "Net interest income").

Question: {question}"""


def main() -> int:
    raw = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    rows = [SimpleNamespace(**u) for u in raw if u.get("source") == "docling-row"]
    by_label = {}
    for u in rows:
        by_label.setdefault(u.quote.split(" | ")[0].strip().lower(), u)

    lines = ["# HyDE line-item test", "",
             "The model names the report's line item first; the value is then read "
             "from that row (no retrieval embeddings).", "",
             "| set | n | correct | accuracy |", "|---|---|---|---|"]
    for name, path in SETS.items():
        questions = [q for q in load_jsonl(Path(path)) if q.get("gold_value") is not None]

        def ask(q):
            text, _u = DeepSeekClient().complete(
                [{"role": "user", "content": PROMPT.format(question=q["question"])}])
            label = text.strip().strip('"').lower()
            row = by_label.get(label)
            if row is None:
                # a looser match: any label containing the generated words
                words = [w for w in label.split() if len(w) > 3]
                for lab, cand in by_label.items():
                    if words and all(w in lab for w in words):
                        row = cand
                        break
            if row is None or not row.numbers:
                return "miss"
            return "correct" if value_matches(row.numbers[0], q["gold_value"]) else "wrong"

        with ThreadPoolExecutor(max_workers=6) as pool:
            outcomes = list(pool.map(ask, questions))
        counts = Counter(outcomes)
        n = len(outcomes)
        lines.append(f"| {name} | {n} | {counts.get('correct',0)} | "
                     f"{counts.get('correct',0)/n:.2f} |")
    Path("reports/HYDE.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
