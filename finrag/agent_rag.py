"""The agentic answer layer: tools, a hand-written loop, and enforcement.

The model chooses tools and writes the prose. What it may **not** do is invent a
number: after it answers, every figure in the sentence is looked up in the
quotes it cited, and the answer is withheld if one is missing. That is the same
bargain as the citation-first pipeline, moved one layer up — from "which units
may I answer from" to "may I say this sentence at all".
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Any

from .ingest import parse_numbers
from .retrieve import Bm25Index, Chunk

MAX_TOOL_CALLS = 6
YEAR = re.compile(r"\b(19|20)\d{2}\b")
_MONTHS = ("January|February|March|April|May|June|July|August|September|"
           "October|November|December")
# both orders appear in filings: "31 December 2024" and "December 31, 2024"
RANGE = re.compile(r"\b\d{1,3}\s*[-–—]\s*\d{1,3}\b")   # "56-65", a label not a claim
DATE = re.compile(
    rf"\b(?:\d{{1,2}}\s+(?:{_MONTHS})|(?:{_MONTHS})\s+\d{{1,2}}),?\s*\d{{0,4}}\b",
    re.I)

SYSTEM_PROMPT = """You answer questions about financial documents using tools.

Reply with ONE JSON object per turn, nothing else.

To use a tool (prefer search_expanded — it rewrites the question and reranks):
{"tool": "search_expanded", "query": "net profit", "k": 5}
{"tool": "search_bm25", "query": "net profit", "k": 5}
{"tool": "search_semantic", "query": "how much did the bank earn", "k": 5}
{"tool": "read_unit", "unit_id": "U:abc123"}
{"tool": "search_expanded", "query": "loans and advances to customers", "k": 5}
{"tool": "find_row", "label": "gross loans and advances to customers"}
{"tool": "read_table", "unit_id": "U:abc123"}
{"tool": "related_rows", "unit_id": "U:abc123"}
{"tool": "unit_scope", "unit_id": "U:abc123"}
{"tool": "aggregate", "unit_ids": ["U:aaa", "U:bbb"], "op": "sum"}
{"tool": "find_all", "query": "loans and advances", "k": 10}
{"tool": "rank_rows", "query": "segment", "k": 8, "descending": true}
{"tool": "read_chart", "unit_id": "U:abc123"}

To answer:
{"answer": "The Group's net profit was RMB5,255,815 thousand in 2024.",
 "citations": ["U:4bf507ea4a"]}

For a computed total:
{"answer": "The total of net interest income and net non-interest income was
 RMB25,481,589 thousand.",
 "citations": ["U:aaa", "U:bbb"],
 "computation": {"op": "sum", "unit_ids": ["U:aaa", "U:bbb"]}}

Rules:
- Financial tables have several numeric columns. The header row says which is
  which, usually 2024 | 2023 | Change. The FIRST numeric column is the current
  year; the second is the prior year. Read the column the question asks for.
- Every number in your answer must appear in a quote you cite.
- Never round or rescale a figure. Copy the digits exactly as the cited quote
  writes them, sign included: "RMB77,215 thousand", not "RMB77 million";
  "(10,488,740)" when the row is negative.
- Cite only unit ids that a tool returned to you.
- Units beginning "[chart]" are extracted from an image by a vision model. Their
  values are written "panel: label value"; use them when the question asks for a
  share or percentage shown in a chart.
- If the question names a line item (for example "Operating income"), call
  find_row with that exact label first. Search often returns section headings
  that repeat the label but carry no number; find_row returns the actual row.
- If a question asks about the Group, the Bank or a total, call unit_scope on a
  row to see which statement it belongs to before citing it.
- A single row cannot be judged. If a row looks right, call read_table on it to
  see the whole statement, then answer from the row that matches the question.
- If a search returns nothing useful, try search_expanded, which rewrites the
  question into the wording annual reports use ("charge" -> "losses").
- If the evidence does not contain the answer, say so and cite nothing.
- For "sum up" / "total" questions, call aggregate on the operand rows; the
  answer must state the computed result and cite every operand row, and include
  the same "computation" object.
- For any derived number (difference, ratio, growth %, margin), include
  "computation": {"expr": "100 * (b - a) / a", "vars": {"a": "U:…", "b": "U:…"}}
  with every variable unit cited; the verifier evaluates the expression.
- For "find all" / "list" questions, call find_all and include every matching row
  in the answer, with all of them cited.
- For "rank" / "order" questions, call rank_rows and give the ordered list with
  the values from the rows; cite each row.
- If a question asks about a chart or figure and the figure unit has no numbers,
  call read_chart on that unit to read it with the vision model.
- Do not use outside knowledge. Do not guess.
- A figure in the notes may belong to a segment or a subsidiary. If the question
  asks about the Group or the Bank, prefer units whose "section" names a
  primary statement over notes and segment reporting.
"""

FIGURE_PROMPT = """
Chart and figure questions:
- Call search_figures first to locate the figure. It ranks figures by the labels
  printed inside them (a chart's axis, legend and category names); searching the
  general index will not find a figure whose caption is generic.
{"tool": "search_figures", "query": "board composition gender", "k": 3}
- Then call read_chart on the returned figure unit to read the pixels. A figure
  unit has no numbers until the vision model has read it.
"""


EXPAND_PROMPT = """Rewrite the question as three short search queries, using the
wording an annual report would use. Prefer the formal line-item names.
Also write:
- "hyde": one sentence the annual report would plausibly contain that answers
  the question (you may invent the number; use the report's wording);
- "label": the single line-item name the report would use, exactly as a row
  label would look.
Reply with JSON only:
{{"queries": ["...", "...", "..."], "hyde": "...", "label": "..."}}

Question: {question}"""


PRIMARY_HINTS = ("consolidated statement", "statement of financial position",
                 "key accounting data", "analysis of financial statements",
                 "summary of accounting", "statement of profit or loss")
NOTES_HINT = "notes to"
SEGMENT_HINTS = ("segment", "related part", "by geography", "by business", "subsidiar")

FINANCE_SYNONYMS = {
    "loan": "gross loans and advances to customers",
    "deposit": "gross deposits from customers",
    "impairment": "impairment losses on assets",
    "charge": "impairment losses on assets",
    # question phrasing -> the line item a filing actually uses
    "cost to run": "operating expenses",
    "core lending": "net interest income",
    "non-lending": "net non-interest income",
    "fee and other": "net non-interest income",
    "set aside for loans": "impairment losses on assets",
    "tax charge": "income tax expense",
    "profit before the tax": "profit before taxation",
    "profit before any tax": "profit before taxation",
    "bottom line": "net profit",
    "what did the bank actually make": "net profit",
    "lending after paying for funding": "net interest income",
    "income before costs": "operating income",
    "fee income before costs": "fee and commission income",
    "interest spread on loans": "net interest spread",
    "workforce cost": "employee benefit expenses",
    "lend out after provisions": "loans and advances to customers",
    "keep with the bank": "gross deposits from customers",
    "share of total assets was loans": "loans and advances to customers",
    "individual customers": "personal loans",
    "lent to individual": "personal loans",
    "financial investment portfolio": "financial investments",
    "on deposit with other banks": "deposits with banks and other financial institutions",
    "profit and other gains": "total comprehensive income",
}


def scope_weight(section: str, query: str) -> float:
    """Prefer primary statements over notes for Group-level questions.

    The same label appears on the primary statement (Group) and in the notes
    (segment or subsidiary). Section context is the only thing that separates
    them, so it is used as a ranking prior.
    """
    if not any(word in query.lower() for word in ("group", "bank", "total")):
        return 1.0
    text = (section or "").lower()
    if any(hint in text for hint in PRIMARY_HINTS):
        return 1.8
    if NOTES_HINT in text:
        return 0.7
    return 1.0


_RATE_TABLE = re.compile(
    r"interest-earning assets|interest-bearing liabilities|average balance|average yield",
    re.I)
_RATE_WORDS = ("average", "yield", "margin", "interest rate", "spread", "cost of funds")


def label_weight(label: str, query: str) -> float:
    """A 'Gross ...' row is not the default balance-sheet line unless asked."""
    if label.lower().startswith("gross ") and "gross" not in query.lower():
        return 0.5
    return 1.0


def caption_weight(caption: str, query: str) -> float:
    """Down-weight interest-rate tables for questions that ask for a balance."""
    if _RATE_TABLE.search(caption or "") and not any(
            w in query.lower() for w in _RATE_WORDS):
        return 0.35
    return 1.0


def rrf_fuse(rankings: list[list[str]], k: int = 60) -> list[str]:
    """Reciprocal rank fusion; equal weights, as corpchat's fusion does."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, uid in enumerate(ranking, start=1):
            scores[uid] = scores.get(uid, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda uid: -scores[uid])


def expand_query(client, question: str) -> list[str]:
    """Ask the model for the document's vocabulary; never fail the run for it."""
    try:
        from .llm import parse_turn
        text, _usage = client.complete(
            [{"role": "user", "content": EXPAND_PROMPT.format(question=question)}])
        turn = parse_turn(text) or {}
        variants = [str(v).strip() for v in turn.get("queries", []) if str(v).strip()]
        mode = os.environ.get("EXPANSION_MODE", "none")
        keys = {"multi": ("hyde", "label"), "label": ("label",),
                "hyde": ("hyde",), "none": ()}.get(mode, ("hyde", "label"))
        for key in keys:
            value = str(turn.get(key, "") or "").strip()
            if value:
                variants.append(value)
        extra = [canonical for stem, canonical in FINANCE_SYNONYMS.items()
                 if stem in question.lower() and canonical not in variants]
        return list(dict.fromkeys([question] + variants + extra))[:8]
    except Exception:                                    # noqa: BLE001
        return [question]


def unit_view(unit, header: str = "") -> dict[str, Any]:
    view = {"unit_id": unit.unit_id, "doc": unit.doc, "page": unit.page,
            "channel": unit.channel, "numbers": list(unit.numbers),
            "quote": unit.quote[:600]}
    section = getattr(unit, "section", "")
    if section:
        view["section"] = section
    caption = getattr(unit, "table_caption", "")
    if caption:
        view["table_caption"] = caption[:160]
    if header and header != unit.quote:
        view["table_header"] = header[:200]
    return view


@dataclass
class Tools:
    units: list
    vector_index: Any | None = None
    expander: Any | None = None
    reranker: Any | None = None
    vision: Any | None = None
    sufficiency: bool = False
    _by_id: dict = field(init=False, default_factory=dict)
    _bm25: Bm25Index | None = field(init=False, default=None)
    _headers: dict = field(init=False, default_factory=dict)
    _blocks: dict = field(init=False, default_factory=dict)
    _graph: Any | None = field(init=False, default=None)
    _kg: Any | None = field(init=False, default=None)
    _block_list: list = field(init=False, default_factory=list)
    _figure_index: Bm25Index | None = field(init=False, default=None)
    _figure_caption_index: Bm25Index | None = field(init=False, default=None)

    def __post_init__(self) -> None:
        self._by_id = {u.unit_id: u for u in self.units}
        # figures have no text of their own: give them the caption line above
        # them so a question can find the figure and read_chart can read it
        try:
            from .figures import figure_caption, figure_search_text
            for u in self.units:
                if (getattr(u, "channel", "") == "figure"
                        and (getattr(u, "quote", "") or "").strip() in ("", "[figure]")):
                    caption = figure_caption(self.units, u)
                    if caption:
                        u.quote = f"[figure] {caption[:200]}"
            # a figure's own search index: labels printed inside its box, not
            # the generic caption (which is drowned out by twelve thousand
            # table rows when figures compete in the one general index)
            figures, captions = Bm25Index(), Bm25Index()
            for u in self.units:
                if getattr(u, "channel", "") != "figure":
                    continue
                text = figure_search_text(self.units, u)
                if text:
                    figures.add(Chunk(doc_id=u.unit_id, page=u.page, text=text))
                caption = figure_caption(self.units, u)
                if caption:
                    captions.add(Chunk(doc_id=u.unit_id, page=u.page, text=caption))
            figures.finalize()
            captions.finalize()
            self._figure_index = figures
            self._figure_caption_index = captions
        except Exception:                                 # noqa: BLE001
            pass
        index = Bm25Index()
        for unit in self.units:
            index.add(Chunk(doc_id=unit.unit_id, page=unit.page,
                            text=f"{unit.quote} {unit.channel}"))
        index.finalize()
        self._bm25 = index
        from .graph import UnitGraph
        from .kg import KnowledgeGraph
        from .tables import table_blocks
        self._graph = UnitGraph.build(self.units)
        self._kg = KnowledgeGraph.build(self.units)
        self._block_list = table_blocks(self.units)
        for number, block in enumerate(self._block_list):
            for unit in block:
                self._blocks[unit.unit_id] = number
        # the topmost row on a page is taken to be its table header
        for unit in sorted(self.units, key=lambda u: (-u.bbox[3], u.bbox[0])):
            if getattr(unit, "source", "") == "docling-row":
                self._headers.setdefault((unit.doc, unit.page), unit.quote)

    # -- tool implementations ---------------------------------------------
    def search_bm25(self, query: str, k: int = 5) -> list[dict]:
        hits = self._bm25.ranked_docs(query, k=k)
        out = []
        for uid in hits:
            unit = self._by_id.get(uid)
            if unit:
                out.append(unit_view(unit, self._headers.get((unit.doc, unit.page), "")))
        return out

    def search_semantic(self, query: str, k: int = 5) -> list[dict]:
        if self.vector_index is None:
            return []
        hits = self.vector_index.search(query, k=k)
        out = []
        for uid, _score in hits:
            unit = self._by_id.get(uid)
            if unit:
                out.append(unit_view(unit, self._headers.get((unit.doc, unit.page), "")))
        return out

    def search_expanded(self, query: str, k: int = 5) -> list[dict]:
        """Search every wording of the question and fuse the rankings."""
        variants = self.expander(query) if self.expander else [query]
        rankings: list[list[str]] = []
        for variant in variants:
            bm = self._bm25.ranked_docs(variant, k=20) if self._bm25 else []
            rankings.append(bm)
            if self.vector_index is not None:
                rankings.append([uid for uid, _s in
                                 self.vector_index.search(variant, k=20)])
        rankings = [r for r in rankings if r]
        if not rankings:
            return []
        fused = [uid for uid in rrf_fuse(rankings) if uid in self._by_id]
        position = {uid: i for i, uid in enumerate(fused)}
        group_query = any(w in query.lower() for w in ("group", "bank", "total"))

        def weight(uid):
            unit = self._by_id[uid]
            w = caption_weight(getattr(unit, "table_caption", ""), query)
            w *= label_weight(unit.quote.split(" | ")[0], query)
            loc = (getattr(unit, "section", "") + " " +
                   getattr(unit, "note_topic", "")).lower()
            if "pledged" in loc and "pledge" not in query.lower():
                w *= 0.4                      # pledged assets, not the balance itself
            if group_query:
                w *= scope_weight(getattr(unit, "section", ""), query)
            return w

        fused.sort(key=lambda uid: -(
            1.0 / (60 + position[uid] + 1) * weight(uid)))
        if self.reranker is not None and fused:
            candidates = fused[:30]
            pairs = [(query, self._by_id[uid].quote) for uid in candidates]
            try:
                scores = self.reranker.predict(pairs)
                order = sorted(range(len(candidates)), key=lambda i: -float(scores[i]))
                fused = [candidates[i] for i in order] + fused[30:]
            except Exception:                            # noqa: BLE001
                pass
        return [unit_view(self._by_id[uid], self._headers.get(
                    (self._by_id[uid].doc, self._by_id[uid].page), ""))
                for uid in fused[:k]]

    def find_row(self, label: str, k: int = 5) -> list[dict]:
        """Match a line-item name against row labels only.

        Statements name things in their own vocabulary — "gross loans and
        advances to customers" — and a question says "loans". Searching whole
        rows buries the label among numbers; this searches the label alone.
        """
        words = [w for w in re.findall(r"[a-z]{3,}", label.lower())
                 if w not in STOPWORDS]
        if not words:
            return []
        scored = []
        for unit in self.units:
            if getattr(unit, "source", "") != "docling-row":
                continue
            text = unit.quote.split(" | ")[0].lower()
            hits = sum(1 for w in words if w in text)
            if hits:
                # prefer the label that adds the fewest extra words; a "Gross"
                # label is not the balance-sheet line unless the query says gross
                extra = len(set(re.findall(r"[a-z]{3,}", text)) - set(words))
                score = hits / len(words) - 0.05 * min(extra, 5)
                if text.startswith("gross ") and "gross" not in words:
                    score -= 0.15
                scored.append((score, unit))
        scored.sort(key=lambda pair: -pair[0])
        return [unit_view(unit, self._headers.get((unit.doc, unit.page), ""))
                for _score, unit in scored[:k]]

    def unit_scope(self, unit_id: str) -> dict:
        """Where a unit sits: statement family, note topic, section."""
        if self._kg is None:
            return {"error": "graph unavailable"}
        scope = self._kg.scope_of(unit_id)
        unit = self._kg.unit(unit_id)
        return {"unit_id": unit_id, **scope,
                "statement_kind": unit.get("statement_kind", ""),
                "page": unit.get("page")}

    def related_rows(self, unit_id: str, limit: int = 8) -> list[dict]:
        """Rows linked to this one: same label elsewhere, then the same table."""
        if self._graph is None:
            return []
        return [unit_view(u, self._headers.get((u.doc, u.page), ""))
                for u in self._graph.neighbours(unit_id, limit=limit)]

    def read_table(self, unit_id: str, limit: int = 40) -> dict:
        """Every row of the table the given row belongs to."""
        number = self._blocks.get(unit_id)
        if number is None:
            return {"error": f"{unit_id} is not a table row"}
        block = self._block_list[number]
        header = self._headers.get((block[0].doc, block[0].page), "")
        return {"section": getattr(block[0], "section", ""),
                "header": header[:200],
                "rows": [{"unit_id": u.unit_id, "row": u.quote[:200]}
                         for u in block[:limit]],
                "total_rows": len(block)}

    def read_unit(self, unit_id: str) -> dict:
        unit = self._by_id.get(unit_id)
        if not unit:
            return {"error": f"unknown unit {unit_id}"}
        return unit_view(unit, self._headers.get((unit.doc, unit.page), ""))

    def read_chart(self, unit_id: str) -> dict:
        """Read a figure crop with the vision model and attach its values."""
        u = self._by_id.get(unit_id)
        if u is None or getattr(u, "channel", "") != "figure":
            return {"error": "not a figure unit"}
        if self.vision is None:
            return {"error": "vision model not configured"}
        try:
            record = self.vision(u)
        except Exception as exc:                         # noqa: BLE001
            return {"error": f"vision failed: {exc}"}
        values = [v for v in (record.get("values") or [])
                  if isinstance(v, dict) and isinstance(v.get("value"), (int, float))]
        text = "; ".join(f"{v.get('label', '')}: {v['value']}" for v in values)
        if text:
            u.quote = (u.quote + " " + text).strip()
            from .ingest import parse_numbers
            nums, _flag = parse_numbers(text)
            u.numbers = list(u.numbers) + nums
        return {"unit_id": unit_id, "kind": record.get("kind"),
                "title": record.get("title", ""), "values": values[:40]}

    def aggregate(self, unit_ids: list[str], op: str = "sum") -> dict:
        """Compute over row values; the operation is recorded so it can be checked."""
        vals, missing = [], []
        for uid in unit_ids:
            u = self._by_id.get(uid)
            if u is None or not u.numbers:
                missing.append(uid)
                continue
            vals.append(u.numbers[0])
        if not vals:
            return {"error": "no numeric operands"}
        if op == "sum":
            result = sum(vals)
        elif op == "mean":
            result = sum(vals) / len(vals)
        elif op == "count":
            result = float(len(vals))
        elif op == "min":
            result = min(vals)
        elif op == "max":
            result = max(vals)
        else:
            return {"error": f"unknown op {op}"}
        return {"op": op, "operands": vals, "result": result,
                "unit_ids": unit_ids, "missing": missing}

    def _label_rows(self, query: str) -> list:
        tokens = [t for t in re.findall(r"[a-z]{3,}", query.lower()) if t]
        scored = []
        for u in self.units:
            if getattr(u, "source", "") != "docling-row":
                continue
            label = u.quote.split(" | ")[0].strip().lower()
            hit = sum(1 for t in tokens if t in label)
            if hit:
                scored.append((hit, u))
        scored.sort(key=lambda x: (-x[0], x[1].page))
        return [u for _, u in scored]

    def find_all(self, query: str, k: int = 12) -> list[dict]:
        """Rows whose label matches the query words; output is the candidate list."""
        out, seen = [], set()
        for u in self._label_rows(query):
            label = u.quote.split(" | ")[0].strip().lower()
            if label in seen:
                continue
            seen.add(label)
            out.append(unit_view(u, self._headers.get((u.doc, u.page), "")))
            if len(out) >= k:
                break
        return out

    def search_figures(self, query: str, k: int = 5) -> list[dict]:
        """Rank figure units by the labels printed inside them.

        Kept separate from the general index: a figure has a few dozen label
        words against a page's thousands of body words, so in one ranking its
        own chart is never found even when the labels match exactly.
        Captions are a fallback only: they are generic, and a caption-only
        figure ("Share Price and Trading Information") otherwise outranks the
        chart whose labels match the question.
        """
        if self._figure_index is None:
            return []
        hits = self._figure_index.ranked_docs(query, k=k)
        if not hits and self._figure_caption_index is not None:
            hits = self._figure_caption_index.ranked_docs(query, k=k)
        out = []
        for uid in hits:
            unit = self._by_id.get(uid)
            if unit:
                out.append(unit_view(unit, self._headers.get((unit.doc, unit.page), "")))
        return out

    def rank_rows(self, query: str, k: int = 8, descending: bool = True) -> list[dict]:
        """Rows matching the query, sorted by their first numeric value."""
        rows, seen = [], set()
        for u in self._label_rows(query):
            if not u.numbers:
                continue
            label = u.quote.split(" | ")[0].strip().lower()
            if label in seen:
                continue
            seen.add(label)
            rows.append(u)
        rows.sort(key=lambda u: u.numbers[0], reverse=descending)
        out = []
        for u in rows[:k]:
            view = unit_view(u, self._headers.get((u.doc, u.page), ""))
            view["value"] = u.numbers[0]
            out.append(view)
        return out

    def call(self, name: str, args: dict) -> dict:
        if name == "search_semantic" and self.vector_index is None:
            return {"error": "semantic index not loaded for this run; use search_bm25"}
        if name == "search_bm25":
            return {"units": self.search_bm25(str(args.get("query", "")),
                                              int(args.get("k", 5)))}
        if name == "search_semantic":
            return {"units": self.search_semantic(str(args.get("query", "")),
                                                  int(args.get("k", 5)))}
        if name == "search_figures":
            return {"units": self.search_figures(str(args.get("query", "")),
                                                 int(args.get("k", 5)))}
        if name == "unit_scope":
            return {"scope": self.unit_scope(str(args.get("unit_id", "")))}
        if name == "related_rows":
            return {"units": self.related_rows(str(args.get("unit_id", "")))}
        if name == "read_table":
            return self.read_table(str(args.get("unit_id", "")))
        if name == "find_row":
            return {"units": self.find_row(str(args.get("label", "")),
                                           int(args.get("k", 5)))}
        if name == "read_chart":
            return self.read_chart(str(args.get("unit_id", "")))
        if name == "aggregate":
            return self.aggregate([str(x) for x in args.get("unit_ids", [])],
                                  str(args.get("op", "sum")))
        if name == "find_all":
            return {"units": self.find_all(str(args.get("query", "")),
                                           int(args.get("k", 12)))}
        if name == "rank_rows":
            return {"units": self.rank_rows(str(args.get("query", "")),
                                            int(args.get("k", 8)),
                                            bool(args.get("descending", True)))}
        if name == "search_expanded":
            return {"units": self.search_expanded(str(args.get("query", "")),
                                                  int(args.get("k", 5)))}
        if name == "read_unit":
            return {"unit": self.read_unit(str(args.get("unit_id", "")))}
        return {"error": f"unknown tool {name}"}


# --------------------------------------------------------------------------
# enforcement
# --------------------------------------------------------------------------
def answer_numbers(text: str) -> list[float]:
    """Numbers in the prose, ignoring years ("in 2024", "FY2019", "Q2", "3M").

    Commas are removed before the year test so a comma-formatted year is still
    recognised as a year. US filings write fiscal years as FY2018 and company
    names as 3M; both must not become claims. The cost: a genuine quantity of
    2024 would also be dropped — rare enough to accept, and noted rather than
    hidden.
    """
    text = re.sub(r"\b(?:FY|CY)\s?'?(?:19|20)\d{2}\b", " ", text, flags=re.I)
    text = re.sub(r"\bQ[1-4]\b", " ", text, flags=re.I)
    text = re.sub(r"\b\d+[A-Za-z]+\b", " ", text)      # 3M, 5G
    flat = RANGE.sub(" ", DATE.sub(" ", text)).replace(",", "")
    cleaned = YEAR.sub(" ", flat)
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


def verify_answer(answer: str, citations: list[str], units: dict,
                  headers: dict | None = None, question: str = "",
                  graph=None, sufficiency: bool = False,
                  computation: dict | None = None) -> dict:
    """Is this sentence supported by the units it cites?"""
    failures: list[str] = []
    cited = [units[c] for c in citations if c in units]
    missing = [c for c in citations if c not in units]
    if missing:
        failures.append(f"citations unknown: {missing}")

    numbers = answer_numbers(answer)
    if DECLINE.search(answer) and not citations:
        return {"status": "declined", "accepted": False, "failures": [],
                "numbers": numbers}
    if not numbers:
        return {"status": "declined", "accepted": False, "failures": [],
                "numbers": []}

    if not cited:
        failures.append("answer states a number but cites nothing")
        return {"status": "rejected", "accepted": False, "failures": failures,
                "numbers": numbers}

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
        if ids and all(i in citations for i in ids) and op in (
                "sum", "mean", "count", "min", "max", "diff", "ratio", "pct",
                "pct_change", "product"):
            vals = [units[i].numbers[0] for i in ids
                    if i in units and units[i].numbers]
            if len(vals) == len(ids):
                if op == "sum":
                    computed.append(float(sum(vals)))
                elif op == "mean":
                    computed.append(float(sum(vals) / len(vals)))
                elif op == "count":
                    computed.append(float(len(vals)))
                elif op == "min":
                    computed.append(float(min(vals)))
                elif op == "max":
                    computed.append(float(max(vals)))
                elif op == "product":
                    import math
                    computed.append(float(math.prod(vals)))
                elif len(vals) >= 2:
                    a, b = vals[0], vals[1]
                    if op == "diff":
                        computed.append(float(a - b))
                    elif op == "ratio" and b:
                        computed.append(float(a / b))
                    elif op == "pct" and b:
                        computed.append(float(100 * a / b))
                    elif op == "pct_change" and a:
                        computed.append(float(100 * (b - a) / a))
        # an invalid optional computation is ignored, not a refusal: it adds no
        # allowed value, so the numbers still have to be supported some other way
    # scale-aware support: "5,256 million" restates a quote holding 5,255,815
    unsupported = [n for n in numbers
                   if not any(value_matches(n, v) for v in allowed)
                   and not any(value_matches(n, v) for v in computed)]
    if unsupported:
        failures.append(f"numbers not in cited quotes: {unsupported}")

    bad_column = False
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
            bad_column = True

    ok = not failures          # any failed check rejects, L3 and L4 included
    return {"status": "accepted" if ok else "rejected",
            "accepted": ok, "failures": failures, "numbers": numbers}


# --------------------------------------------------------------------------
# the loop
# --------------------------------------------------------------------------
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




STOPWORDS = {"what", "was", "were", "the", "of", "for", "in", "on", "at", "that",
             "this", "how", "much", "did", "does", "do", "a", "an", "and", "or",
             "to", "from", "by", "with", "its", "their", "year", "group", "bank"}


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
