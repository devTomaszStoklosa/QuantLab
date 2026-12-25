"""Exploratory passive alternatives on the study's already adjusted bars."""

import itertools
from math import isfinite, sqrt
from statistics import covariance, fmean, stdev, variance

from quantlab.backtest.run import BacktestRun
from quantlab.core.data.provider import PriceBar
from quantlab.core.universe import Universe


def relative(strategy: list[float], passive: list[float], periods: int) -> dict:
    active = [s - b for s, b in zip(strategy, passive, strict=True)]
    if len(active) < 2:
        return {"reason": "Need at least two returns"}
    mean = fmean(active) * periods
    te = stdev(active) * sqrt(periods)
    var = variance(passive)
    beta = covariance(strategy, passive) / var if var else None
    return {
        "active": mean,
        "trackingError": te,
        "informationRatio": mean / te if te else None,
        "beta": beta,
        "alpha": (fmean(strategy) - beta * fmean(passive)) * periods if beta is not None else None,
    }


def passive_returns(prices: list[list[float]], fee: float) -> list[float]:
    """Equal weights at each close. Pay per dollar traded, including initial entry."""
    weight = 1 / len(prices[0])
    held = [0.0] * len(prices[0])
    result = []
    for before, after in itertools.pairwise(prices):
        cost = fee * sum(abs(weight - w) for w in held)
        values = [weight * b / a for a, b in zip(before, after, strict=True)]
        gross = sum(values)
        result.append(gross - 1 - cost)
        held = [v / gross for v in values]
    return result


def benchmarks(run: BacktestRun, universe: Universe, bars: dict[str, list[PriceBar]]) -> list[dict]:
    proxy = universe.market_proxy
    if not proxy:
        return [{"reason": "No market proxy defined"}]
    definitions = [("buy-hold", [proxy], 0)]
    if proxy == "btc-usdt":
        definitions.append(("equal-daily", [proxy, "eth-usdt"], 10))
    dates = [point.ts for point in run.snapshots]
    quotes = {instrument.quote_asset for instrument in universe.instruments}
    if universe.cash:
        quotes.add(universe.cash.quote_asset)
    results = []
    for name, ids, bps in definitions:
        row = {
            "definition": f"{name}-v1 ({', '.join(ids)})",
            "feeBps": bps,
            "expected": len(dates),
            "exploratory": True,
        }
        results.append(row)
        if len(quotes) != 1:
            row["reason"] = "Missing or mixed currencies"
            continue
        columns = [
            {b.ts: b.close for b in bars.get(i, []) if isfinite(b.close) and b.close > 0}
            for i in ids
        ]
        covered = [d for d in dates if all(d in col for col in columns)]
        row.update(
            covered=len(covered),
            start=str(covered[0]) if covered else None,
            end=str(covered[-1]) if covered else None,
        )
        if len(covered) != len(dates):
            row["reason"] = "Missing benchmark sessions"
        elif len(dates) < 3:
            row["reason"] = "Need at least two returns"
        else:
            prices = [[col[d] for col in columns] for d in dates]
            strategy = [
                b.equity / a.equity - 1
                for a, b in zip(run.snapshots, run.snapshots[1:], strict=False)
            ]
            row.update(
                relative(strategy, passive_returns(prices, bps / 10000), universe.periods_per_year)
            )
    return results
