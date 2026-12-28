"""The knowledge graph: documents, statements, notes, units, metrics, periods.

Nodes are typed; edges say how they relate. The point of the graph is **scope**
(verification level 3): a row belongs to a statement family (primary statements
or notes), a note topic (related parties, segment analysis), a table block, a
metric label and a page. L1 and L2 check the number; only the graph can say
whether the row is the *right row for the question's scope*.

    graph = KnowledgeGraph.build(units)
    graph.scope_of(unit_id)      -> dict(statement, context, note_topic, section)
    graph.scope_problems(question, [unit ids]) -> [str]
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .tables import table_blocks

SEGMENT_HINTS = ("segment", "related part", "subsidiar", "geograph", "by business",
                 "by industry", "by location")
PRIMARY_HINTS = ("statement", "analysis of financial", "key accounting data",
                 "financial highlights", "financial summary",
                 "management discussion", "operating and financial review")


def _statement_of(unit) -> str:
    context = (getattr(unit, "context", "") or "").lower()
    if "notes to" in context:
        return "notes"
    if any(h in context for h in PRIMARY_HINTS):
        return "primary"
    return "other" if context else ""


@dataclass
class KnowledgeGraph:
    nodes: dict[str, dict] = field(default_factory=dict)
    edges: list[tuple[str, str, str]] = field(default_factory=list)   # src, rel, dst
    _out: dict[str, list] = field(default_factory=lambda: defaultdict(list))

    # -- construction ----------------------------------------------------
    @classmethod
    def build(cls, units: list) -> "KnowledgeGraph":
        g = cls()
        for number, block in enumerate(table_blocks(units)):
            for unit in block:
                g._add_unit(unit, block=number)
        for unit in units:
            if unit.unit_id not in g.nodes:
                g._add_unit(unit)
        return g

    def _add(self, node_id: str, kind: str, **data) -> None:
        self.nodes.setdefault(node_id, {"id": node_id, "kind": kind, **data})

    def _edge(self, src: str, rel: str, dst: str) -> None:
        if dst not in self.nodes:
            return
        self.edges.append((src, rel, dst))
        self._out[src].append((rel, dst))

    def _add_unit(self, unit, block: int | None = None) -> None:
        statement = _statement_of(unit)
        context = getattr(unit, "context", "") or ""
        section = getattr(unit, "section", "") or ""
        note = getattr(unit, "note_topic", "") or ""
        self._add(unit.unit_id, "unit", doc=unit.doc, page=unit.page,
                  channel=unit.channel, statement=statement, context=context,
                  section=section, note_topic=note, bbox=list(unit.bbox),
                  statement_kind=getattr(unit, "statement_kind", ""),
                  quote=unit.quote[:200])
        self._add(f"doc:{unit.doc}", "document", name=unit.doc)
        self._edge(unit.unit_id, "in_document", f"doc:{unit.doc}")
        if context:
            key = f"context:{unit.doc}:{context[:60]}"
            self._add(key, "statement", text=context, statement=statement)
            self._edge(unit.unit_id, "in_statement", key)
        if note:
            key = f"note:{unit.doc}:{note[:60]}"
            self._add(key, "note", text=note)
            self._edge(unit.unit_id, "in_note", key)
        if block is not None:
            key = f"table:{unit.doc}:{unit.page}:{block}"
            self._add(key, "table", page=unit.page, block=block)
            self._edge(unit.unit_id, "in_table", key)
        if unit.channel == "table" or getattr(unit, "source", "") == "docling-row":
            label = unit.quote.split(" | ")[0].strip().lower()
            if label:
                key = f"metric:{label[:80]}"
                self._add(key, "metric", label=label[:80])
                self._edge(unit.unit_id, "has_metric", key)

    # -- queries -----------------------------------------------------------
    def unit(self, unit_id: str) -> dict:
        return self.nodes.get(unit_id, {})

    def scope_of(self, unit_id: str) -> dict:
        node = self.unit(unit_id)
        return {"statement": node.get("statement", ""),
                "context": node.get("context", ""),
                "note_topic": node.get("note_topic", ""),
                "section": node.get("section", "")}

    def twins(self, unit_id: str, prefix: str = "metric:") -> list[str]:
        node = self.unit(unit_id)
        label = (node.get("quote") or "").split(" | ")[0].strip().lower()
        if not label:
            return []
        return [dst for rel, dst in self._out.get(unit_id, [])
                if rel == "has_metric" and dst.startswith(prefix)
                and dst == f"metric:{label[:80]}"]

    def scope_problems(self, question: str, cited_ids: list[str]) -> list[str]:
        """Level-3 check: does the cited evidence match the question's scope?

        A row from a segment / related-party note can only answer a question that
        asks about that scope; a row from the statement of changes in equity can
        only answer a question about equity movements. Anything else is a scope
        mismatch even though the quote contains the number.
        """
        q = (question or "").lower()
        problems: list[str] = []
        for uid in cited_ids:
            scope = self.scope_of(uid)
            node = self.unit(uid)
            topic = (scope["note_topic"] + " " + scope["context"]).lower()
            if scope["statement"] == "notes" and any(h in topic for h in SEGMENT_HINTS):
                if not any(w in q for w in ("segment", "related", "subsidiar",
                                            "geograph", "by business", "by industry",
                                            "industry", "location")):
                    problems.append(
                        f"{uid} is from a segment/related-party note "
                        f"({scope['note_topic'] or scope['context'][:40]}), "
                        "which the question does not ask about")
            loc = " ".join(x or "" for x in (
                scope.get("section", ""), scope.get("context", ""),
                scope.get("note_topic", ""))).lower()
            equity_evidence = (
                ("changes in" in loc and ("equity" in loc or "shareholder" in loc))
                # pages whose statement_kind leaked from a cross-reference have a
                # section; the true statement page has no section at all
                or (node.get("statement_kind") == "equity" and not loc.strip()))
            if equity_evidence:
                if not any(w in q for w in ("equity", "reserve", "shareholder",
                                            "dividend", "changes in equity")):
                    problems.append(
                        f"{uid} is from the statement of changes in equity, "
                        "which the question does not ask about")
        return problems

    # -- export ------------------------------------------------------------
    def summary(self) -> dict:
        kinds: dict[str, int] = defaultdict(int)
        for node in self.nodes.values():
            kinds[node["kind"]] += 1
        rels: dict[str, int] = defaultdict(int)
        for _s, rel, _d in self.edges:
            rels[rel] += 1
        return {"nodes": dict(kinds), "edges": dict(rels),
                "total_nodes": len(self.nodes), "total_edges": len(self.edges)}
