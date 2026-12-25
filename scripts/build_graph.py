#!/usr/bin/env python3
"""Build the knowledge graph for a corpus and export it as JSON."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrag.kg import KnowledgeGraph  # noqa: E402
from finrag.real_eval import load_jsonl  # noqa: E402
from finrag.sections import attach_sections  # noqa: E402


def main() -> int:
    units = attach_sections(load_jsonl(Path("annotations/corpus/units.jsonl")))
    graph = KnowledgeGraph.build([SimpleNamespace(**u) for u in units])
    out = Path("annotations/graph.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"nodes": graph.nodes, "edges": graph.edges}) + "\n")
    print(json.dumps(graph.summary(), indent=1))
    print("->", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
