"""Deterministic verification and scoring for the citation-first agent."""
from __future__ import annotations

import re

from .ingest import parse_numbers
from .lexicon import SEGMENT_HINTS, STOPWORDS

YEAR = re.compile(r"\b(19|20)\d{2}\b")
_MONTHS = ("January|February|March|April|May|June|July|August|September|"
           "October|November|December")
# both orders appear in filings: "31 December 2024" and "December 31, 2024"
RANGE = re.compile(r"\b\d{1,3}\s*[-–—]\s*\d{1,3}\b")   # "56-65", a label not a claim
DATE = re.compile(
    rf"\b(?:\d{{1,2}}\s+(?:{_MONTHS})|(?:{_MONTHS})\s+\d{{1,2}}),?\s*\d{{0,4}}\b",
    re.I)
# A 19xx/20xx figure with a currency marker or a magnitude word is a quantity,
# not a year: "$2,018 million" in a US filing. Without this guard the year
# filter below deletes it and verification never checks the claim.
_YEARLIKE = r"(?:(?:19|20)\d{2}|(?:1,9|2,0)\d{2})(?:\.\d+)?"
MONEY_YEAR = re.compile(
    r"(?:(?:US\$|HK\$|\$|USD|HKD|RMB|CNY|EUR|GBP|€|£|¥)\s?" + _YEARLIKE
    + r"|" + _YEARLIKE + r"\s*(?:million|billion|thousand|mn|bn)\b)",
    re.I)


def answer_numbers(text: str) -> list[float]:
    """Numbers in the prose, ignoring years ("in 2024", "FY2019", "Q2", "3M").

    Commas are removed before the year test so a comma-formatted year is still
    recognised as a year. US filings write fiscal years as FY2018 and company
    names as 3M; both must not become claims. A year-like figure with a
    currency marker or magnitude word ("$2,018 million", "2018 million") is a
    quantity and is kept. A bare 2024 is still dropped — rare enough to accept.
    """
    text = re.sub(r"\b(?:FY|CY)\s?'?(?:19|20)\d{2}\b", " ", text, flags=re.I)
    text = re.sub(r"\bQ[1-4]\b", " ", text, flags=re.I)
    protected: list[str] = []

    def protect(match: re.Match) -> str:
        number = re.search(r"\d[\d,]*(?:\.\d+)?", match.group(0))
        protected.append(number.group(0).replace(",", "") if number else "")
        return f" __money_{len(protected) - 1}__ "

    text = MONEY_YEAR.sub(protect, text)
    text = re.sub(r"\b\d+[A-Za-z]+\b", " ", text)      # 3M, 5G
    flat = RANGE.sub(" ", DATE.sub(" ", text)).replace(",", "")
    cleaned = YEAR.sub(" ", flat)
    for i, number in enumerate(protected):
        cleaned = cleaned.replace(f"__money_{i}__", number)
    values, _flag = parse_numbers(cleaned)
    return values


DECLINE = re.compile(
    r"does not (?:contain|state|show)|cannot|can't|no (?:figure|line item|evidence|explicit)"
    r"|not explicitly|unable to", re.I)


YEAR_IN_QUESTION = re.compile(r"\b(20\d{2})\b")


YEAR_CELL = re.compile(r"^(?:19|20)\d{2}$")


def column_map(header: str, row_quote: str):
    """(year, column index in the row) pairs — or None if the table is not safely readable.

    A table is only used when its header parses into years and its width matches
    the row's cell count. Merged headers, stacked years and side-by-side tables
    fail that test, and a check that guesses on them rejects correct answers —
    which is exactly what happened before this guard existed.
    """
    if "|" not in header or "|" not in row_quote:
        return None
    head = [c.strip() for c in header.split("|")]
    row = [c.strip() for c in row_quote.split("|")]
    year_cols = [(i, c) for i, c in enumerate(head) if YEAR_CELL.match(c)]
    if not year_cols:
        return None
    offset = len(row) - len(head)
    if offset not in (0, 1):
        return None
    return [(year, index + offset) for index, year in year_cols]


def column_failures(question: str, cited: list, numbers: list[float],
                    headers: dict) -> list[str]:
    """Is the primary number in the column of the year the question names?

    A row holds every year side by side, so "the quote contains 5,080,903" is
    true whether the question asked 2024 or 2023. The header says which column is
    which. Only the first number is a column claim; the rest ("up 3.44%") merely
    have to be in the row, which the support check already covers. Values are
    compared with scale tolerance, so "5,256 million" satisfies a cell holding
    "5,255,815" thousand.
    """
    years = YEAR_IN_QUESTION.findall(question or "")
    if not numbers or not years:
        return []
    year = years[0]

    for unit in cited:
        mapping = column_map(headers.get((unit.doc, unit.page), ""), unit.quote)
        if not mapping:
            continue                    # table not safely readable: never reject on it
        target = next(((y, i) for y, i in mapping if y == year), None)
        if target is None:
            continue
        _year, index = target
        row_cells = [c.strip() for c in unit.quote.split("|")]
        if index >= len(row_cells):
            continue
        cell = row_cells[index]
        cell_numbers, _flag = parse_numbers(cell)
        claim = numbers[0]
        if any(value_matches(claim, n) for n in cell_numbers):
            return []                   # one cited row confirms the column
        return [f"{claim:g} not in the {year} column of {unit.unit_id} "
                f"(that column holds {cell or 'nothing'})"]
    return []


def evaluate_expression(expr: str, env: dict[str, float]) -> float:
    """A tiny safe arithmetic evaluator for derived numbers (ratios, growth %)."""
    import ast
    funcs = {"sum": lambda *xs: sum(xs), "mean": lambda *xs: sum(xs) / len(xs),
             "min": min, "max": max, "abs": abs}

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id not in env:
                raise ValueError(f"unknown variable {node.id}")
            return float(env[node.id])
        if isinstance(node, ast.UnaryOp):
            value = ev(node.operand)
            if isinstance(node.op, ast.USub):
                return -value
            if isinstance(node.op, ast.UAdd):
                return value
        if isinstance(node, ast.BinOp):
            left, right = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.Pow):
                return left ** right
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in funcs and not node.keywords:
                return float(funcs[node.func.id](*[ev(a) for a in node.args]))
        raise ValueError("unsupported expression")

    return ev(ast.parse(expr, mode="eval"))


def apply_operation(op: str, values: list[float]) -> float | None:
    """Evaluate a named aggregation; shared by Tools.aggregate and the verifier."""
    import math
    if not values:
        return None
    if op == "sum":
        return float(sum(values))
    if op == "mean":
        return float(sum(values) / len(values))
    if op == "count":
        return float(len(values))
    if op == "min":
        return float(min(values))
    if op == "max":
        return float(max(values))
    if op == "product":
        return float(math.prod(values))
    if len(values) < 2:
        return None
    a, b = values[0], values[1]
    if op == "diff":
        return float(a - b)
    if op == "ratio" and b:
        return float(a / b)
    if op == "pct" and b:
        return float(100 * a / b)
    if op == "pct_change" and a:
        return float(100 * (b - a) / a)
    return None


def verify_answer(answer: str, citations: list[str], units: dict,
                  headers: dict | None = None, question: str = "",
                  graph=None, sufficiency: bool = False,
                  computation: dict | None = None) -> dict:
    """Is this sentence supported by the units it cites?"""
    from .obligations import extract_obligations
    obligations = extract_obligations(question).as_dict() if question else {}
    failures: list[str] = []
    cited = [units[c] for c in citations if c in units]
    missing = [c for c in citations if c not in units]
    if missing:
        failures.append(f"citations unknown: {missing}")

    numbers = answer_numbers(answer)
    if DECLINE.search(answer) and not citations:
        return {"status": "declined", "accepted": False, "failures": [],
                "numbers": numbers, "obligations": obligations}
    if not numbers:
        return {"status": "declined", "accepted": False, "failures": [],
                "numbers": [], "obligations": obligations}

    if not cited:
        failures.append("answer states a number but cites nothing")
        return {"status": "rejected", "accepted": False, "failures": failures,
                "numbers": numbers, "obligations": obligations}

    allowed: list[float] = []
    for unit in cited:
        allowed.extend(abs(v) for v in unit.numbers)
        # the quote's text counts too: a chart label like "100% 90" carries a
        # number that is not one of the unit's parsed values
        text_numbers, _flag = parse_numbers(unit.quote)
        allowed.extend(abs(v) for v in text_numbers)
    # a total computed from cited rows is allowed *if* it is stated and matches
    computed: list[float] = []
    if isinstance(computation, dict) and computation.get("expr"):
        variables = computation.get("vars") or {}
        ids = [str(v) for v in variables.values()]
        if ids and all(i in citations for i in ids):
            env = {}
            ok = True
            for name, uid in variables.items():
                unit = units.get(str(uid))
                if unit is None or not unit.numbers:
                    ok = False
                    break
                env[name] = abs(float(unit.numbers[0]))
            if ok:
                try:
                    computed.append(evaluate_expression(str(computation["expr"]), env))
                except Exception:                         # noqa: BLE001
                    pass
    elif isinstance(computation, dict) and computation.get("op"):
        ids = [str(x) for x in computation.get("unit_ids", [])]
        op = str(computation.get("op", "sum"))
        if ids and all(i in citations for i in ids):
            vals = [units[i].numbers[0] for i in ids
                    if i in units and units[i].numbers]
            if len(vals) == len(ids):
                value = apply_operation(op, vals)
                if value is not None:
                    computed.append(value)
        # an invalid optional computation is ignored, not a refusal: it adds no
        # allowed value, so the numbers still have to be supported some other way
    # scale-aware support: "5,256 million" restates a quote holding 5,255,815
    unsupported = [n for n in numbers
                   if not any(value_matches(n, v) for v in allowed)
                   and not any(value_matches(n, v) for v in computed)]
    if unsupported:
        failures.append(f"numbers not in cited quotes: {unsupported}")

    if graph is not None:
        failures.extend(graph.scope_problems(question or "", citations))

    if sufficiency and citations:
        from .obligations import sufficiency_problems
        failures.extend(sufficiency_problems(
            question or "", [units[c] for c in citations if c in units],
            headers or {}, numbers=numbers))

    segment_users = [u for u in cited
                     if any(h in getattr(u, "section", "").lower()
                            for h in SEGMENT_HINTS)]
    asks_group = any(w in (question or "").lower()
                     for w in ("group", "the bank", "total"))
    if segment_users and asks_group and not any(
            "group" == getattr(u, "scope", "") for u in cited):
        failures.append("a Group-level question cited segment/related-party evidence")

    if headers and not unsupported:
        # a computed total is not a cell of the cited row: keep it out of the
        # column check, or a correct sum is rejected for not matching its operand
        direct = [n for n in numbers
                  if not any(value_matches(n, c) for c in computed)]
        column = column_failures(question, cited, direct, headers)
        if column:
            failures.extend(column)

    ok = not failures          # any failed check rejects, L3 and L4 included
    return {"status": "accepted" if ok else "rejected",
            "accepted": ok, "failures": failures, "numbers": numbers,
            "obligations": obligations}


# --------------------------------------------------------------------------
# the loop
# --------------------------------------------------------------------------

def value_matches(claim: float, gold: float, rel: float = 1e-3) -> bool:
    """Compare a claim with gold, allowing for scale and sign conventions.

    Annual reports mix scales: a table headed `RMB'000` says `5,255,815` while
    the prose beside it says `RMB5,256 million` — the same fact, rounded. And
    expenses appear in parentheses, so the signed value is negative while the
    sentence reads "operating expenses were 10,488,740".

    Both are conventions, not errors, so both are absorbed here. The tolerance
    is 0.1% *of the gold value*, which covers rounding to the nearest million
    without accepting a genuinely different figure.
    """
    g = abs(gold)
    if g == 0:
        return abs(claim) < 1e-9
    for factor in (1.0, 1e3, 1e6, 1e-3, 1e-6):
        # relative only: a 0.5 absolute floor let 7,777,777 match 8.04 via 1e-6
        if abs(abs(claim) * factor - g) <= rel * g:
            return True
    return False





def _label_match(question: str, unit) -> float:
    """How much of the question's vocabulary appears in the row's label."""
    words = {w for w in re.findall(r"[a-z]{3,}", question.lower())
             if w not in STOPWORDS}
    label = {w for w in re.findall(r"[a-z]{3,}", unit.quote.split(" | ")[0].lower())}
    if not words or not label:
        return 0.0
    return len(words & label) / len(words)


def claim_number(question: str, numbers: list[float], cited: list) -> float:
    """The number the sentence is really claiming.

    A good answer can name two real figures from two adjacent rows ("net profit
    5,255,815 ... attributable to ordinary shareholders 4,305,815"). Taking the
    first one punishes the sentence for being complete. Pick the number whose
    cited row best matches the question — and, on a tie, the row from a primary
    statement rather than the notes.
    """
    best, best_score = numbers[0], -1.0
    for number in numbers:
        for unit in cited:
            if not any(value_matches(v, number) for v in unit.numbers):
                continue
            score = _label_match(question, unit)
            if "notes to" not in getattr(unit, "section", "").lower():
                score += 0.25
            if score > best_score:
                best, best_score = number, score
    return best


def score_answer(result: dict, gold: float | None,
                 alternatives: list[float] | None = None) -> str:
    """One outcome per question: correct / wrong / rejected / declined.

    A rejection is not a wrong answer: the system withheld a claim it could not
    support. Counting the two together would hide exactly the behaviour the
    enforcement exists to produce.
    """
    verification = result["verification"]
    if verification["status"] == "declined":
        return "declined"
    if not verification["accepted"]:
        return "rejected"
    if gold is None:
        return "answered"
    numbers = verification["numbers"]
    if not numbers:
        return "declined"

    # A long answer can mention six figures; only the first is the claim. Taking
    # any match would let an answer that lists a whole row count as correct for
    # every question about that row.
    # Measured alternative: pick the number whose cited row matches the question
    # (claim_number below). It scored 5.3/10 against 6.0 for first-number, so the
    # simple rule stays. The helper is kept because the audit depends on it.
    claim = numbers[0]
    sustained = any(value_matches(claim, g) for g in [gold] + list(alternatives or []))
    if not sustained and DECLINE.search(result.get("answer", "")):
        return "declined"
    return "correct" if sustained else "wrong"
