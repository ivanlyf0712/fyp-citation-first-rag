"""Tests for the aggregate / find_all / rank_rows tools and computed answers."""
from __future__ import annotations

from types import SimpleNamespace

from finrag.agent_rag import Tools, verify_answer


def _unit(uid, quote, nums, page=1):
    return SimpleNamespace(unit_id=uid, doc="d.pdf", page=page, channel="table",
                           quote=quote, numbers=nums, value=None, value_flag="",
                           source="docling-row", bbox=(0, 0, 10, 10),
                           section="Consolidated income statement", context="",
                           note_topic="")


UNITS = [
    _unit("U:a", "Net interest income | 15,542,470", [15542470.0]),
    _unit("U:b", "Net non-interest income | 9,939,119", [9939119.0]),
    _unit("U:c", "Operating income | 25,481,589", [25481589.0]),
]


def test_aggregate_sum():
    tools = Tools(UNITS)
    result = tools.aggregate(["U:a", "U:b"], "sum")
    assert result["result"] == 25481589.0
    assert result["operands"] == [15542470.0, 9939119.0]


def test_rank_and_find():
    tools = Tools(UNITS)
    ranked = tools.rank_rows("income", k=3)
    assert ranked[0]["quote"].startswith("Operating income")
    assert ranked[-1]["quote"].startswith("Net non-interest income")
    assert tools.find_all("net interest", k=1)[0]["quote"].startswith("Net interest income")


def test_computation_is_verified():
    units = {u.unit_id: u for u in UNITS}
    ok = verify_answer("The total was 25,481,589.",
                       ["U:a", "U:b"], units,
                       computation={"op": "sum", "unit_ids": ["U:a", "U:b"]})
    assert ok["accepted"]
    # uncited operand
    bad = verify_answer("The total was 25,481,589.", ["U:a"], units,
                        computation={"op": "sum", "unit_ids": ["U:a", "U:b"]})
    assert not bad["accepted"]
    # answer that does not state the computed result
    bad2 = verify_answer("The total was 15,542,470.", ["U:a", "U:b"], units,
                         computation={"op": "sum", "unit_ids": ["U:a", "U:b"]})
    assert not bad2["accepted"]


def test_read_chart_attaches_values():
    """The read_chart tool turns a figure unit into quantified evidence."""
    figure = SimpleNamespace(unit_id="U:fig", doc="d.pdf", page=86, channel="figure",
                             quote="[figure]", numbers=[], value=None, value_flag="",
                             source="docling-figure", bbox=(0, 0, 100, 100),
                             section="", context="", note_topic="")
    tools = Tools([figure], vision=lambda u: {
        "kind": "pie", "title": "Board composition",
        "values": [{"label": "Male: 8", "value": 80.0}]})
    record = tools.read_chart("U:fig")
    assert record["values"][0]["value"] == 80.0
    assert "80.0" in figure.quote
    assert 80.0 in figure.numbers
    assert tools.read_chart("U:missing")["error"]


def test_figure_caption_linking():
    """Figure units get the caption line above them so search can find them."""
    text = SimpleNamespace(unit_id="U:t", doc="d.pdf", page=86, channel="text",
                           quote="An analysis of the Board's composition is set out below:",
                           numbers=[], value=None, value_flag="", source="docling-text",
                           bbox=(0, 700, 100, 720), section="", context="", note_topic="")
    figure = SimpleNamespace(unit_id="U:f", doc="d.pdf", page=86, channel="figure",
                             quote="[figure]", numbers=[], value=None, value_flag="",
                             source="docling-figure", bbox=(0, 600, 100, 690),
                             section="", context="", note_topic="")
    tools = Tools([text, figure])
    assert "Board's composition" in tools._by_id["U:f"].quote
