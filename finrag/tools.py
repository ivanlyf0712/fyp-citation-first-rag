"""The tool layer: search, reading, aggregation and figure tools."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any

from .prompts import EXPAND_PROMPT
from .retrieve import Bm25Index, Chunk
from .verify import apply_operation
from .lexicon import (FINANCE_SYNONYMS, NOTES_HINT, PRIMARY_HINTS, STOPWORDS)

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
        result = apply_operation(op, vals)
        if result is None:
            return {"error": f"unknown op {op}"}
        return {"op": op, "operands": vals, "result": result,
                "unit_ids": unit_ids, "missing": missing}

    def verification_context(self) -> dict:
        """What the verifier needs, so the loop does not reach into private state."""
        return {"units": self._by_id, "headers": self._headers,
                "graph": getattr(self, "_kg", None),
                "sufficiency": getattr(self, "sufficiency", False)}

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
