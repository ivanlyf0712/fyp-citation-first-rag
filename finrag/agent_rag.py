"""The agentic answer layer: the run loop and the enforcement hook.

Tools live in finrag.tools, the deterministic checks and scoring in
finrag.verify; the names are re-exported here for backward compatibility.
"""

from __future__ import annotations

import json

from .lexicon import (FINANCE_SYNONYMS, NOTES_HINT, PRIMARY_HINTS, SEGMENT_HINTS,
                      STOPWORDS)
from .prompts import EXPAND_PROMPT, FIGURE_PROMPT, SYSTEM_PROMPT
from .tools import (Tools, caption_weight, expand_query, label_weight, rrf_fuse,
                    scope_weight, unit_view)
from .verify import (DATE, DECLINE, RANGE, YEAR, YEAR_CELL, YEAR_IN_QUESTION,
                     answer_numbers, claim_number, column_failures, column_map,
                     evaluate_expression, score_answer, value_matches, verify_answer)

MAX_TOOL_CALLS = 6

__all__ = [
    "MAX_TOOL_CALLS", "Tools", "SYSTEM_PROMPT", "FIGURE_PROMPT", "EXPAND_PROMPT",
    "FINANCE_SYNONYMS", "NOTES_HINT", "PRIMARY_HINTS", "SEGMENT_HINTS",
    "STOPWORDS", "caption_weight", "expand_query", "label_weight", "rrf_fuse",
    "scope_weight", "unit_view", "DATE", "DECLINE", "RANGE", "YEAR", "YEAR_CELL",
    "YEAR_IN_QUESTION", "answer_numbers", "claim_number", "column_failures",
    "column_map", "evaluate_expression", "score_answer", "value_matches",
    "verify_answer", "run",
]


def run(question: str, client, tools: Tools, max_calls: int = MAX_TOOL_CALLS,
        enforce: bool = True, examples: list[dict] | None = None) -> dict:
    if tools.expander is None:
        tools.expander = lambda q: expand_query(client, q)
    system = SYSTEM_PROMPT
    if getattr(tools, "vision", None) is not None:
        system += "\n" + FIGURE_PROMPT
    if examples:
        block = ["", "Examples of similar questions and the row that answered them:"]
        for ex in examples:
            block.append(f"Q: {ex['question']}\nRow: {ex['row']}")
        system = SYSTEM_PROMPT + "\n" + "\n".join(block)
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": question}]
    trace: list[dict] = []
    answer, citations = "", []
    computation = None
    repaired = False

    for _step in range(max_calls + 1):
        text, usage = client.complete(messages)
        turn = _parse(text)
        if turn is None:
            if repaired:
                answer, citations = "", []
                break
            repaired = True
            messages += [{"role": "assistant", "content": text},
                         {"role": "user",
                          "content": 'Reply with one JSON object and nothing else.'}]
            continue

        if "answer" in turn:
            answer = str(turn.get("answer", ""))
            citations = [str(c) for c in turn.get("citations", []) or []]
            computation = turn.get("computation")
            break

        name = str(turn.get("tool", ""))
        result = tools.call(name, turn)
        trace.append({"tool": name, "args": {k: v for k, v in turn.items()
                                             if k != "tool"},
                      "returned": len(result.get("units", []))})
        messages += [{"role": "assistant", "content": json.dumps(turn)},
                     {"role": "user", "content": json.dumps({"tool_result": result})}]
    else:
        turn = {}
        for _attempt in range(2):
            messages.append({"role": "user", "content":
                             'No tool calls left. Answer now with '
                             '{"answer": "...", "citations": ["U:..."]}'})
            text, _usage = client.complete(messages)
            turn = _parse(text) or {}
            if "answer" in turn:
                break
        answer = str(turn.get("answer", ""))
        citations = [str(c) for c in turn.get("citations", []) or []]
        computation = turn.get("computation")

    verification = verify_answer(answer, citations, tools._by_id,
                                 headers=tools._headers, question=question,
                                 graph=getattr(tools, "_kg", None),
                                 sufficiency=getattr(tools, "sufficiency", False),
                                 computation=computation if isinstance(computation, dict) else None)
    # The draft is what the model said; `answer` is what the user is allowed to
    # see. With enforcement off they are the same, which is exactly the condition
    # the project measures against.
    withheld = enforce and not verification["accepted"]
    return {"question": question,
            "answer": "" if withheld else answer,
            "draft": answer,
            "withheld": withheld,
            "citations": citations,
            "verification": verification, "trace": trace,
            "computation": computation,
            "tool_calls": len(trace),
            "usage": getattr(client, "calls", [])}


def _parse(text: str) -> dict | None:
    from .llm import parse_turn
    return parse_turn(text)


