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
