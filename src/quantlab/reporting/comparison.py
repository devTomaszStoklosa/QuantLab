"""Partition-specific evidence for the read-only comparison view."""

import hashlib
import math
from statistics import stdev

from quantlab.backtest.run import BacktestRun
from quantlab.core.universe import Universe

FIELDS = (
    "start",
    "end",
    "calendar",
    "currency",
    "returns",
    "benchmark",
    "annualization",
    "costModel",
    "sessions",
)


def context(run: BacktestRun, universe: Universe) -> dict:
    quotes = {instrument.quote_asset for instrument in universe.instruments}
    dates = ",".join(point.ts.isoformat() for point in run.snapshots)
    returns = [
        b.equity / a.equity - 1 for a, b in zip(run.snapshots, run.snapshots[1:], strict=False)
    ]
    return {
        "calendar": "daily" if universe.trades_every_day else "exchange sessions",
        "currency": quotes.pop() if len(quotes) == 1 else None,
        "returns": "excess" if universe.cash else "total",
        "benchmark": universe.cash.symbol if universe.cash else "none",
        "annualization": universe.periods_per_year,
        "sessions": hashlib.sha256(dates.encode()).hexdigest() if dates else None,
        "volatility": stdev(returns) * math.sqrt(universe.periods_per_year)
        if len(returns) > 1
        else None,
        "costs": sum(
            a.equity * sum(b.costs.values())
            for a, b in zip(run.snapshots, run.snapshots[1:], strict=False)
        )
        if dates
        else None,
    }


def warnings(left: dict, right: dict) -> list[str]:
    reasons = []
    for key in FIELDS:
        a, b = left.get(key), right.get(key)
        if a is None or b is None:
            reasons.append(f"Missing metadata: {key}")
        elif a != b:
            reasons.append(
                "Observation dates differ" if key == "sessions" else f"{key}: {a} vs {b}"
            )
    return reasons


def compare(rows: dict[str, dict]) -> None:
    for name, row in rows.items():
        row["pairs"] = {}
        for peer, other in rows.items():
            if name != peer:
                reasons = warnings(row, other)
                row["pairs"][peer] = {"compatible": not reasons, "warnings": reasons}
