"""FinanceBench (open subset): numeric gold answers and answer outcomes.

The 150 open questions mix numeric and qualitative answers. The first
FinanceBench evaluator took the first number anywhere in the gold answer, so a
qualitative answer that mentioned a number was scored as a numeric item
(56 of the 94 items it evaluated). Only a gold answer that is a single
quantity — ``$8.70``, ``1.9%``, ``0.66`` — is a numeric item here.
"""
from __future__ import annotations

import re

from .verify import answer_numbers, value_matches

NUMERIC_GOLD = re.compile(
    r"^\s*[-+]?\$?\s?\d[\d,]*(?:\.\d+)?\s*"
    r"(?:%|percent|million|billion|thousand|mn|bn|x)?\s*\.?\s*$",
    re.I)
_NUMBER = re.compile(r"[-+]?\$?\s?\d[\d,]*(?:\.\d+)?")

OUTCOMES = ("correct", "withheld_correct", "wrong_admitted", "wrong_withheld",
            "declined", "rejected")


def numeric_gold(answer: str | None) -> float | None:
    """The value if the whole gold answer is one quantity, else None."""
    text = (answer or "").strip()
    if not text or not NUMERIC_GOLD.match(text):
        return None
    match = _NUMBER.search(text)
    if not match:
        return None
    return float(match.group(0).replace("$", "").replace(",", "").strip())


def score_outcome(answer: str, gold: float, *, accepted: bool, status: str,
                  alternatives: list[float] | None = None,
                  rel: float = 1e-3) -> str:
    """Outcome that keeps an admitted wrong answer apart from a withheld one.

    ``accepted`` is the verification result, so the report can show both what
    the system would show and what it correctly withheld.
    """
    numbers = answer_numbers(answer)
    if not numbers:
        return "declined" if status == "declined" else "rejected"
    golds = [gold] + list(alternatives or [])
    matched = any(value_matches(n, g, rel=rel) for n in numbers for g in golds)
    if matched:
        return "correct" if accepted else "withheld_correct"
    return "wrong_admitted" if accepted else "wrong_withheld"
