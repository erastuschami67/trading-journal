import json

import pytest

from trade import encode_journal_fields


def test_empty_journal():

    assert encode_journal_fields() == {}
    assert encode_journal_fields({}) == {}


def test_complete_journal():

    journal = {
        "strategy": "Smart Money Concepts",
        "timeframe": "M15",
        "trading_session": "London",
        "setup_tags": ["FVG", "MSS", "Liquidity Sweep"],
        "plan_followed": "yes",
        "notes": "Waited for market structure confirmation.",
    }

    result = encode_journal_fields(journal)

    assert result["strategy"] == journal["strategy"]
    assert result["timeframe"] == "M15"
    assert result["trading_session"] == "London"
    assert result["plan_followed"] == "yes"
    assert result["notes"] == journal["notes"]

    assert json.loads(result["setup_tags"]) == (
        journal["setup_tags"]
    )


def test_partial_journal():

    result = encode_journal_fields({
        "timeframe": "M5"
    })

    assert result == {"timeframe": "M5"}


def test_clear_optional_fields():

    result = encode_journal_fields({
        "strategy": None,
        "notes": None,
        "plan_followed": None,
        "setup_tags": [],
    })

    assert result["strategy"] is None
    assert result["notes"] is None
    assert result["plan_followed"] is None
    assert json.loads(result["setup_tags"]) == []


@pytest.mark.parametrize(
    "value",
    ["yes", "no", "partial", None],
)
def test_valid_plan_adherence(value):

    result = encode_journal_fields({
        "plan_followed": value
    })

    assert result["plan_followed"] == value


@pytest.mark.parametrize(
    "journal",
    [
        {"unknown_field": "value"},
        {"user_id": 999},
        {"strategy": 123},
        {"timeframe": True},
        {"trading_session": []},
        {"setup_tags": "FVG"},
        {"setup_tags": None},
        {"setup_tags": ["FVG", 123]},
        {"plan_followed": "invalid"},
        {"notes": 123},
        "invalid journal",
        [],
    ],
)
def test_invalid_journal(journal):

    with pytest.raises(ValueError):
        encode_journal_fields(journal)


def test_unicode_journal():

    result = encode_journal_fields({
        "notes": "Trading discipline — confirmed.",
        "setup_tags": ["London", "MSS ✓"],
    })

    assert result["notes"] == (
        "Trading discipline — confirmed."
    )

    assert json.loads(result["setup_tags"]) == [
        "London",
        "MSS ✓",
    ]