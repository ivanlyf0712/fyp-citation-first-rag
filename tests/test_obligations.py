"""Tests for the typed obligations a question imposes."""

from __future__ import annotations

from finrag.obligations import extract_obligations
from finrag.verify import verify_answer


def test_obligations_are_extracted_from_question_text():
    o = extract_obligations("What was the Group's net profit in 2024?")
    assert o.period == ("2024",)
    assert o.comparison is False
    assert "net" in o.metric and "profit" in o.metric
    assert "group" in o.scope

    o = extract_obligations("What was the percentage growth in the Bank's "
                            "impairment charge compared with 2023?")
    assert o.comparison is True
    assert "2023" in o.period
    assert "percent" in o.unit
    assert "bank" in o.scope


def test_obligations_are_part_of_the_verification_result():
    result = verify_answer("The figure was 2,024.", [], {},
                           question="What was net profit in 2024?")
    assert result["obligations"]["period"] == ["2024"]
