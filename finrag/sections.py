"""Attach section context to units, from the headings already in the corpus.

Contextual retrieval (Anthropic, 2024) prepends document context to each chunk
before embedding; the reported effect is a 35% cut in top-20 retrieval failures.
The equivalent here is cheaper: the headings are already parsed as text units, so
each unit can inherit the nearest heading above it on the page.

The point is scope. "Operating expenses" on the primary statement is the Group's;
the same label in the notes belongs to a segment or a subsidiary. Without the
section, a retriever cannot tell them apart, and a citation check cannot either.
"""

from __future__ import annotations

import re

HEADING_MAX = 90

# be more careful: attach two layers — the nearest heading (fine, for display) and
# the nearest *major* heading (the statement or note family, for scope checks).
_MAJOR = re.compile(
    r"(notes to the|consolidated statement|statement of financial position|"
    r"statement of profit|analysis of financial statements|key accounting data|"
    r"financial highlights|financial summary|management discussion)", re.I)
_NOTE_TITLE = re.compile(r"^\d{1,2}\s+[A-Z][A-Z ,&'()\-]{3,}$|^\d{1,2}\s+[A-Z]{2,}")

_STATEMENT_KINDS = [
    ("income", re.compile(r"statement of profit or loss|income statement|profit or loss and other comprehensive", re.I)),
    ("balance", re.compile(r"statement of financial position|balance sheet", re.I)),
    ("cashflow", re.compile(r"statement of cash flows|cash flow statement", re.I)),
    ("equity", re.compile(r"statement of changes in equity|changes in shareholders.? equity|statement of changes in shareholders", re.I)),
    ("notes", re.compile(r"notes to the (consolidated )?financial statements", re.I)),
]


def _statement_kind(page_units) -> str:
    """Which statement family does this page carry? From its own text."""
    found = []
    for unit in page_units:
        if unit.get("channel") != "text":
            continue
        for kind, pattern in _STATEMENT_KINDS:
            if pattern.search(unit.get("quote") or ""):
                found.append(kind)
                break
    if not found:
        return ""
    for kind in ("income", "balance", "cashflow", "equity", "notes"):
        if kind in found:
            return kind
    return ""
_MARKER = re.compile(r"^(?:[IVX]+\.|\(\w+\)|\d+\.|Notes to|[A-Z][A-Z0-9 ,&()'’\-]+$)")


def is_heading(unit) -> bool:
    """A short, unpunctuated line that looks like a title rather than prose."""
    if unit["channel"] != "text":
        return False
    quote = unit["quote"].strip()
    if not quote or len(quote) > HEADING_MAX or quote.endswith("."):
        return False
    if quote.startswith("(Unit") or quote.startswith("Unit:"):
        return False
    letters = [c for c in quote if c.isalpha()]
    upper_ratio = sum(c.isupper() for c in letters) / max(1, len(letters))
    return bool(_MARKER.match(quote)) or upper_ratio > 0.6


def attach_sections(units: list[dict]) -> list[dict]:
    """Give every unit the nearest heading above it on its page (in place)."""
    pages: dict[tuple, list[dict]] = {}
    for unit in units:
        pages.setdefault((unit.get("doc"), unit.get("page")), []).append(unit)

    for page_units in pages.values():
        headings = sorted((u for u in page_units if is_heading(u)),
                          key=lambda u: u["bbox"][3])   # bottom-to-top
        captions = sorted((u for u in page_units
                           if u.get("channel") == "text"
                           and (u.get("quote") or "").lower().startswith("the following table")),
                          key=lambda u: u["bbox"][3])
        page_kind = _statement_kind(page_units)
        for unit in page_units:
            unit["statement_kind"] = page_kind
            top = unit["bbox"][3]
            above = [h for h in headings if h["bbox"][3] >= top - 1.0]
            section = above[0] if above else None        # nearest heading above
            unit["section"] = (section["quote"][:HEADING_MAX] if section else "")
            # nearest *major* heading above (statement family / notes family)
            majors = [h for h in above if _MAJOR.search(h["quote"])]
            major = majors[-1] if majors else None
            unit["context"] = (major["quote"][:HEADING_MAX] if major else "")
            # within the notes, the nearest numbered note title (e.g. "47 RELATED PARTIES")
            titles = [h for h in above if _NOTE_TITLE.match(h["quote"].strip())]
            unit["note_topic"] = (titles[0]["quote"][:HEADING_MAX] if titles else "")
            # the caption line of the table the unit sits in ("The following table ...")
            cap_above = [c for c in captions if c["bbox"][3] >= top - 1.0]
            unit["table_caption"] = (cap_above[0]["quote"][:200] if cap_above else "")
    return units
