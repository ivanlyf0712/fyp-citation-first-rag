"""FinanceBench helpers: numeric-only gold and shown-vs-withheld outcomes."""
from __future__ import annotations

from finrag.financebench import numeric_gold, score_outcome


def test_numeric_gold_requires_a_single_quantity():
    assert numeric_gold("$1577.00") == 1577.0
    assert numeric_gold("1.9%") == 1.9
    assert numeric_gold("0") == 0.0
    assert numeric_gold("No, the company is managing its CAPEX efficiently; "
                        "CAPEX/Revenue Ratio: 5.1%") is None
    assert numeric_gold("Operating Margin has decreased by 1.7% primarily "
                        "due to one-off charges") is None


def test_outcome_separates_shown_and_withheld_wrong_answers():
    assert score_outcome("It was 100.", 100, accepted=True,
                         status="accepted") == "correct"
    assert score_outcome("It was 100.", 100, accepted=False,
                         status="rejected") == "withheld_correct"
    assert score_outcome("It was 200.", 100, accepted=True,
                         status="accepted") == "wrong_admitted"
    assert score_outcome("It was 200.", 100, accepted=False,
                         status="rejected") == "wrong_withheld"
    assert score_outcome("I cannot find that.", 100, accepted=False,
                         status="declined") == "declined"


def test_outcome_uses_the_money_year_and_tolerance():
    assert score_outcome("AMCOR's Adj. EBITDA was $2,018mn in FY 2023",
                         2018.0, accepted=True, status="accepted") == "correct"
    assert score_outcome("It was 8.738.", 8.7, accepted=True,
                         status="accepted") == "wrong_admitted"
    assert score_outcome("It was 8.738.", 8.7, accepted=True,
                         status="accepted", rel=0.01) == "correct"
