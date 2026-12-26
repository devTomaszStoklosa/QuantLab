"""Descriptive holdout evidence, independent of the frozen gates."""

from collections.abc import Callable
from datetime import date
from itertools import pairwise

from quantlab.attribution.trade_ledger import (
    Trade,
    build_trade_ledger,
    by_asset_class,
    by_holding_period,
    by_instrument,
    group_pnl,
)
from quantlab.backtest.run import BacktestRun
from quantlab.core.data.cache import read_cached_bars
from quantlab.core.data.provider import PriceBar
from quantlab.core.data.quality import quality_report, reference_sessions
from quantlab.core.universe import Universe
from quantlab.strategy.selected_parameter import SelectedParameter, SelectionRecord
from quantlab.validation.holdout import FrozenHoldout, HoldoutRecord


def holdout_net_pnl(
    run: BacktestRun, bars: dict[str, list[PriceBar]], universe: Universe
) -> dict[str, dict[str, float]]:
    """Trade totals only. Neither regime labels nor individual prices are published."""
    labels = {snapshot.ts: "undefined" for snapshot in run.snapshots}
    trades = build_trade_ledger(run, bars, labels)
    groups: dict[str, Callable[[Trade], str]] = {
        "asset_class": by_asset_class(universe),
        "instrument": by_instrument,
        "holding_period": by_holding_period,
        "exit_year": lambda trade: str(trade.exit_ts.year),
    }
    return {
        name: {key: group.total_net_pnl for key, group in group_pnl(trades, group_by).items()}
        for name, group_by in groups.items()
    }


def reconstruct_first_choice(frozen: FrozenHoldout, record: HoldoutRecord) -> SelectionRecord:
    """Replay only the first January decision from the original Binance cache.

    The cache key spans the whole fetch. Discard the holdout before building
    any PriceBar. Later years would require holdout prices, so never replay them.
    """
    config = frozen.config
    if (record.hypothesis, record.frozen_at_commit, record.start, record.end) != (
        config.hypothesis,
        frozen.frozen_at_commit,
        config.start,
        config.end,
    ):
        raise ValueError("The opening does not match the frozen definition")
    parameters = config.parameters
    universe = Universe.load(parameters.universe)
    strategy = parameters.build_strategy()
    if not isinstance(strategy, SelectedParameter):
        raise TypeError("This hypothesis does not select a parameter")
    if universe.source != "binance" or not universe.is_static or universe.cash:
        raise ValueError("Reconstruction requires a static Binance universe without cash")
    first = parameters.fetch_start(config.start, universe)
    cutoff = date(config.start.year, 1, 1)
    bars = {}
    for instrument in universe.instruments_between(config.start, config.end):
        cached = read_cached_bars(universe.source, instrument.id, first, config.end)
        history = [
            PriceBar.from_json(bar)
            for bar in cached or []
            if date.fromisoformat(str(bar["ts"])[:10]) < cutoff
        ]
        if (
            not history
            or (cutoff - history[-1].ts).days != 1
            or any(a.ts >= b.ts for a, b in pairwise(history))
            or any(bar.instrument_id != instrument.id or bar.ts < first for bar in history)
        ):
            raise ValueError(f"Missing or incomplete opening cache for {instrument.id}")
        bars[instrument.id] = history
    if quality_report(bars, reference_sessions(universe, bars)).errors:
        raise ValueError("Invalid pre-selection data in the opening cache")
    return strategy.choice(bars, config.start.year)
