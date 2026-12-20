from quantlab.reporting.comparison import FIELDS, compare


def test_only_matching_partitions_are_compatible():
    base = dict.fromkeys(FIELDS, "same") | {"returns": "total", "benchmark": "none"}
    rows = {
        "base": base,
        "equal": base.copy(),
        "cash": base | {"returns": "excess", "benchmark": "BIL"},
        "dates": base | {"start": "2021-01-01", "sessions": "other"},
        "unknown": base | {"currency": None},
    }
    compare(rows)
    pairs = base["pairs"]
    assert pairs["equal"] == {"compatible": True, "warnings": []}
    assert pairs["cash"]["warnings"] == ["returns: total vs excess", "benchmark: none vs BIL"]
    assert pairs["dates"]["warnings"] == ["start: same vs 2021-01-01", "Observation dates differ"]
    assert pairs["unknown"]["warnings"] == ["Missing metadata: currency"]
    assert not rows["unknown"]["pairs"]["base"]["compatible"]
