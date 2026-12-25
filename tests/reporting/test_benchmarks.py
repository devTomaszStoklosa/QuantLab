from datetime import date
from math import sqrt
from types import SimpleNamespace

import pytest

from quantlab.core.universe import Universe
from quantlab.reporting.benchmarks import benchmarks, passive_returns, relative


def test_two_period_year():
    # s = 1% + 2b. Active returns are 1%, 3%.
    result = relative([0.01, 0.05], [0, 0.02], 2)
    assert result == pytest.approx(
        {"active": 0.04, "trackingError": 0.02, "informationRatio": 2, "alpha": 0.02, "beta": 2}
    )


def test_degenerate_series():
    same = relative([0, 1], [0, 1], 252)
    assert same["trackingError"] == 0
    assert same["informationRatio"] is None
    flat = relative([0, 1], [1, 1], 252)
    assert flat["beta"] is flat["alpha"] is None
    assert flat["trackingError"] == pytest.approx(sqrt(126))
    assert "reason" in relative([1], [1], 252)


def test_weight_drift_is_paid_at_next_rebalance():
    # After the first move weights are 2/3 and 1/3, turnover = 1/3.
    assert passive_returns([[1, 1], [2, 1], [2, 1]], 0.001) == pytest.approx([0.499, -0.001 / 3])


def test_missing_session_is_never_filled_from_tomorrow_and_no_fx_conversion():
    universe = Universe.load("mvp-crypto")
    points = [SimpleNamespace(ts=date(2020, 1, i), close=i, equity=i) for i in range(1, 4)]
    run = SimpleNamespace(snapshots=points)
    bars = {"btc-usdt": points, "eth-usdt": points[::2]}
    single, basket = benchmarks(run, universe, bars)
    assert single["trackingError"] == 0
    assert basket["covered"] == 2
    assert basket["reason"] == "Missing benchmark sessions"
    assert "active" not in basket
    universe.instruments[1].quote_asset = "EUR"
    assert all("currencies" in row["reason"] for row in benchmarks(run, universe, bars))
