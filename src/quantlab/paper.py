"""Offline, single-instrument forward simulation for the frozen q23 demo."""

import json
import math
import sqlite3
from collections import deque
from collections.abc import Iterable
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

from pydantic import BaseModel

from quantlab.backtest.event_driven import engine
from quantlab.backtest.event_driven.execution import NextBarExecution
from quantlab.backtest.event_driven.feed import BarFeed
from quantlab.backtest.event_driven.fills import FullFill
from quantlab.backtest.event_driven.orders import Order, OrderRecord
from quantlab.backtest.event_driven.portfolio import Portfolio
from quantlab.backtest.sizing import equal_weight_by_sign
from quantlab.core.data.provider import PriceBar
from quantlab.costs.naive import NaiveCostModel
from quantlab.research.decisions import Decision
from quantlab.strategy.signal import Signal
from quantlab.strategy.time_series_momentum import TimeSeriesMomentum

CANDIDATE = Decision(
    hypothesis="demo_paper",
    runId="synthetic-v1",
    version=1,
    previous=0,
    author="demo",
    at=datetime(2025, 1, 1, tzinfo=UTC),
    reason="Test session-by-session execution offline",
    kind="paper_candidate",
)
VERSION = "demo_paper_v1"
SYMBOL = "SYN"
CAPITAL = 10_000.0
LOOKBACK = 2
BPS = 5.0
CLOSES = (100, 101, 104, 103, 99, 98, 102, 105, 101, 100, 103, 104)


def demo_bars() -> Iterable[PriceBar]:
    previous = CLOSES[0]
    for day, close in enumerate(CLOSES, start=1):
        opening = previous + 0.5
        yield PriceBar(
            instrument_id=SYMBOL,
            ts=CANDIDATE.at.date() + timedelta(days=day),
            open=opening,
            high=max(opening, close),
            low=min(opening, close),
            close=float(close),
            volume=100_000.0,
            source="synthetic",
        )
        previous = close


class Checkpoint(BaseModel):
    bar: PriceBar
    signals: list[Signal]
    pending: list[Order]
    fills: list[OrderRecord]
    cash: float
    quantity: float
    equity: float
    costs: float


def _step(history: list[PriceBar], previous: Checkpoint | None) -> Checkpoint:
    """Restore only the state needed by daily momentum with full next-open fills."""
    bar = history[-1]
    feed = BarFeed({SYMBOL: history})
    portfolio = Portfolio(CAPITAL, NaiveCostModel(BPS), feed)
    execution = NextBarExecution("open")
    fills = FullFill()
    if previous:
        portfolio.cash = previous.cash
        if previous.quantity:
            portfolio.quantities[SYMBOL] = previous.quantity
        feed.advance(previous.bar.ts)
        execution.submit(previous.pending, feed, fills)
    feed.advance(bar.ts)
    portfolio.apply(execution.due("open", feed, fills))
    signals = TimeSeriesMomentum(LOOKBACK).generate_signals(feed.history(), bar.ts)
    pending = portfolio.rebalance(equal_weight_by_sign(signals), bar.ts)
    return Checkpoint(
        bar=bar,
        signals=signals,
        pending=pending,
        fills=portfolio.records,
        cash=portfolio.cash,
        quantity=portfolio.quantities.get(SYMBOL, 0.0),
        equity=portfolio.equity(),
        costs=(previous.costs if previous else 0.0) + sum(r.cost for r in portfolio.records),
    )


def _register(db: sqlite3.Connection) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS experiments (
            version TEXT PRIMARY KEY, registration TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions (
            version TEXT, instrument TEXT, day TEXT, checkpoint TEXT,
            PRIMARY KEY (version, instrument, day)
        );
        CREATE TABLE IF NOT EXISTS corrections (
            version TEXT, instrument TEXT, day TEXT, received_after TEXT, replacement TEXT,
            PRIMARY KEY (version, instrument, day, replacement)
        );
    """)
    registration = json.dumps(
        {
            "decision": CANDIDATE.model_dump(mode="json"),
            "instrument": SYMBOL,
            "strategy": "time_series_momentum",
            "lookback": LOOKBACK,
            "capital": CAPITAL,
            "bps": BPS,
            "execution": "next-open",
        },
        sort_keys=True,
    )
    with db:
        db.execute("INSERT OR IGNORE INTO experiments VALUES (?, ?)", (VERSION, registration))
        stored = db.execute(
            "SELECT registration FROM experiments WHERE version=?", (VERSION,)
        ).fetchone()[0]
        if stored != registration:
            raise ValueError("Frozen experiment changed: register a new version")


def simulate(directory: Path, bars: Iterable[PriceBar]) -> tuple[list[Checkpoint], int]:
    """Commit each observation before requesting the next one from the stream."""
    directory.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(directory / "journal.sqlite3")) as db:
        _register(db)
        key = (VERSION, SYMBOL)
        rows = db.execute(
            "SELECT checkpoint FROM sessions WHERE version=? AND instrument=? ORDER BY day", key
        )
        states = [Checkpoint.model_validate_json(row[0]) for row in rows]
        history = {s.bar.ts: s.bar for s in states}
        window = deque(history.values(), maxlen=LOOKBACK + 1)
        last = states[-1].bar.ts if states else CANDIDATE.at.date()
        for bar in bars:
            if (bar.instrument_id, bar.source) != (SYMBOL, "synthetic") or bar.delisting:
                raise ValueError("Only synthetic SYN trading bars are supported")
            if not all(math.isfinite(p) and p > 0 for p in (bar.open, bar.close)):
                raise ValueError("Invalid execution or valuation price")
            day = bar.ts.isoformat()
            if bar.ts in history:
                if history[bar.ts] != bar:
                    with db:
                        db.execute(
                            "INSERT OR IGNORE INTO corrections VALUES (?, ?, ?, ?, ?)",
                            (
                                *key,
                                day,
                                last.isoformat(),
                                json.dumps(bar.to_json(), sort_keys=True),
                            ),
                        )
                continue
            if bar.ts != last + timedelta(days=1):
                raise ValueError(f"Expected session {last + timedelta(days=1)}, got {day}")
            history[bar.ts] = bar
            window.append(bar)
            state = _step(list(window), states[-1] if states else None)
            with db:
                db.execute(
                    "INSERT INTO sessions VALUES (?, ?, ?, ?)",
                    (*key, day, state.model_dump_json()),
                )
            states.append(state)
            last = bar.ts
        count = db.execute(
            "SELECT COUNT(*) FROM corrections WHERE version=? AND instrument=?", key
        ).fetchone()[0]
        return states, count


def report(states: list[Checkpoint], corrections: int) -> str:
    """Reconcile the observed prefix with a batch q2 run through its last snapshot."""
    last = states[-1]
    reference = engine.run(
        strategy=TimeSeriesMomentum(LOOKBACK),
        cost_model=NaiveCostModel(BPS),
        bars={SYMBOL: [s.bar for s in states]},
        universe_name=SYMBOL,
        start=states[0].bar.ts,
        end=last.bar.ts,
        seed=0,
        git_sha="synthetic",
        strategy_name="time_series_momentum",
        strategy_params={"lookback_days": LOOKBACK},
        execution=NextBarExecution("open"),
        capital=CAPITAL,
    )
    quantity = sum(r.filled_quantity for r in reference.orders)
    costs = sum(r.cost for r in reference.orders)
    cash = CAPITAL
    for order in reference.orders:
        if order.fill_price is not None:
            cash -= order.filled_quantity * order.fill_price + order.cost
    max_error = max(
        abs(s.equity - snapshot.equity * CAPITAL)
        for s, snapshot in zip(states, reference.run.snapshots, strict=True)
    )
    same_fills = [r for s in states for r in s.fills] == reference.orders
    return (
        f"SYMULACJA offline | {VERSION} | {SYMBOL} | {last.bar.ts} | sesje: {len(states)}\n"
        f"Pozycja: {last.quantity:z.6f} | gotówka: {last.cash:.2f} | "
        f"kapitał: {last.equity:.2f} | koszty: {last.costs:.2f}\n"
        f"Oczekujące: {len(last.pending)} | pominięte korekty: {corrections}\n"
        f"Różnice względem q2 (next-open): pozycja {last.quantity - quantity:z.6f}, "
        f"gotówka {last.cash - cash:z.6f}, koszty {last.costs - costs:z.6f}, "
        f"max |Δ kapitału| {max_error:z.6f}, realizacje {'zgodne' if same_fills else 'różne'}"
    )
