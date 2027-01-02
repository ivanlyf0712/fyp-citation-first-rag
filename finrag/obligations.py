"""Level 4: evidence sufficiency as a checked contract.

A question imposes obligations. An answer is only admissible when the cited
evidence covers every one of them:

* **period** — a year named in the question must be a column of the cited table;
* **operands** — a comparison, ratio or share needs at least two distinct facts;
* **metric** — at least one cited unit must actually name what is asked about.

Levels 1-3 check the number, its year and its scope. Level 4 asks the question
the others cannot: *is the evidence set that answers the question entirely
present?* The failure it targets is the missing operand, not the wrong cell.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .verify import value_matches

STOP = {"what", "was", "were", "the", "of", "for", "in", "on", "at", "that", "this",
        "how", "much", "many", "did", "does", "do", "a", "an", "and", "or", "to",
        "from", "by", "with", "its", "their", "year", "group", "bank", "total",
        "during", "reporting", "period", "ended", "compared", "with", "as"}

TWO_OPERAND = re.compile(
    r"\b(ratio|rate|share|percentage|percent|margin|growth|increase|decrease|"
    r"change|compare|compared|difference|per share|times)\b", re.I)
YEAR = re.compile(r"\b(?:19|20)\d{2}\b")


SCOPE_PATTERNS = {
    "group": r"\b(?:group|consolidated)\b",
    "bank": r"\bbank(?:'s)?\b",
    "segment": r"\bsegment\b",
    "related": r"\brelated[\s-]?part(?:y|ies)\b",
    "equity": r"\b(?:equity|shareholder|reserve|dividend)\b",
    "subsidiary": r"\bsubsidiar",
    "geography": r"\b(?:geograph|by location|by region)\b",
    "business": r"\b(?:by business|by industry)\b",
}
UNIT_PATTERNS = {
    "percent": r"%\s|percent|percentage",
    "ratio": r"\bratio\b",
    "per_share": r"\bper share\b",
    "times": r"\btimes\b",
    "margin": r"\bmargin\b",
    "rate": r"\brate\b",
}


@dataclass(frozen=True)
class Obligations:
    """The evidence obligations a question imposes, extracted deterministically."""

    period: tuple[str, ...]
    comparison: bool
    metric: tuple[str, ...]
    scope: tuple[str, ...]
    unit: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        return {"period": list(self.period), "comparison": self.comparison,
                "metric": list(self.metric), "scope": list(self.scope),
                "unit": list(self.unit)}


def extract_obligations(question: str) -> Obligations:
    """Question text -> typed obligations.

    This is deliberately simple and auditable: the period is a year token, the
    comparison flag is the ratio/comparison lexicon, the metric is the content
    words, the scope is the accounting/entity vocabulary and the unit is the
    percentage/ratio vocabulary. It is the object the checks are about; it is not
    yet a full parser of arbitrary questions.
    """
    text = question or ""
    lower = text.lower()
    return Obligations(
        period=tuple(YEAR.findall(text)),
        comparison=needs_two_operands(text),
        metric=tuple(content_words(text)),
        scope=tuple(name for name, pattern in SCOPE_PATTERNS.items()
                    if re.search(pattern, lower)),
        unit=tuple(name for name, pattern in UNIT_PATTERNS.items()
                   if re.search(pattern, lower)),
    )


def content_words(question: str) -> list[str]:
    return [w for w in re.findall(r"[a-z]{3,}", question.lower()) if w not in STOP]


def needs_two_operands(question: str) -> bool:
    return bool(TWO_OPERAND.search(question or ""))


def sufficiency_problems(question: str, cited_units: list, headers: dict,
                         numbers: list[float] | None = None) -> list[str]:
    """Obligations the cited set does not satisfy."""
    problems: list[str] = []
    obligations = extract_obligations(question or "")
    rows = [u for u in cited_units if getattr(u, "channel", "") in ("table", "cell")
            or getattr(u, "source", "") == "docling-row"]

    # a reported ratio in a single quote needs no second operand; a computed one
    # does. The claimed number decides which case we are in.
    reported = bool(numbers) and any(
        any(value_matches(n, v) for v in (u.numbers or ())) for u in cited_units
        for n in numbers)
    if (obligations.comparison and not reported
            and len({u.unit_id for u in cited_units
                     if getattr(u, "channel", "") != "figure"}) < 2):
        problems.append("comparison/ratio question cites only one fact "
                        f"(needs two operands); got {len(cited_units)}")

    years = obligations.period
    if years and rows:
        header = headers.get((rows[0].doc, rows[0].page), "") if headers else ""
        if header and years[0] not in header and all(
                years[0] not in (headers.get((u.doc, u.page), "") if headers else "")
                for u in rows):
            problems.append(f"question names {years[0]} but no cited table has that "
                            "year as a column")

    words = set(obligations.metric)
    if words and cited_units:
        text = " ".join(getattr(u, "quote", "").lower() for u in cited_units)
        overlap = {w for w in words if w in text}
        if not overlap:
            problems.append("no cited unit names the metric asked about")

    return problems
