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
    # an invalid optional computation is ignored; the number must still be
    # supported by the quotes (15,542,470 is in U:a, so it passes)
    fallback = verify_answer("The total was 15,542,470.", ["U:a", "U:b"], units,
                             computation={"op": "sum", "unit_ids": ["U:a", "U:b"]})
    assert fallback["accepted"]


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


def test_figure_search_uses_labels_inside_the_box():
    """A chart is found by the labels printed in it, not its generic caption."""
    caption = SimpleNamespace(unit_id="U:cap", doc="d.pdf", page=86, channel="text",
                              quote="An analysis of the Board's composition is set out below:",
                              numbers=[], value=None, value_flag="", source="docling-text",
                              bbox=(0, 700, 400, 720), section="", context="",
                              note_topic="")
    figure = SimpleNamespace(unit_id="U:fig", doc="d.pdf", page=86, channel="figure",
                             quote="[figure]", numbers=[], value=None, value_flag="",
                             source="docling-figure", bbox=(0, 600, 400, 690),
                             section="", context="", note_topic="")
    male = SimpleNamespace(unit_id="U:male", doc="d.pdf", page=86, channel="text",
                           quote="Male (8)", numbers=[8.0], value=None, value_flag="",
                           source="docling-text", bbox=(10, 620, 60, 635),
                           section="", context="", note_topic="")
    other_caption = SimpleNamespace(unit_id="U:cap2", doc="d.pdf", page=115,
                                    channel="text",
                                    quote="Share Price and Trading Information",
                                    numbers=[], value=None, value_flag="",
                                    source="docling-text", bbox=(0, 700, 400, 720),
                                    section="", context="", note_topic="")
    other = SimpleNamespace(unit_id="U:fig2", doc="d.pdf", page=115, channel="figure",
                            quote="[figure]", numbers=[], value=None, value_flag="",
                            source="docling-figure", bbox=(0, 600, 400, 690),
                            section="", context="", note_topic="")
    tools = Tools([caption, male, figure, other_caption, other])
    hits = tools.search_figures("what share of the board is male", k=3)
    assert hits[0]["unit_id"] == "U:fig"
    # the caption-only figure competes only when no label matches
    assert {h["unit_id"] for h in tools.call("search_figures",
                                             {"query": "share price"})["units"]} == {"U:fig2"}


def test_derived_expression_is_verified():
    from finrag.agent_rag import verify_answer
    units = {u.unit_id: u for u in UNITS}
    # growth % from two cited values: b=9,939,119 vs a=7,351,381 not in UNITS,
    # use a simple sum then a ratio over the two values in UNITS
    expr = {"expr": "100 * a / b", "vars": {"a": "U:a", "b": "U:c"}}
    result = verify_answer("The ratio was 60.98%.", ["U:a", "U:c"], units,
                           computation=expr)
    assert result["accepted"], result["failures"]
    bad = verify_answer("The ratio was 60.98%.", ["U:a"], units, computation=expr)
    assert not bad["accepted"]          # variable b is not cited
