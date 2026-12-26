import json
import socket
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

import pytest
from typer.testing import CliRunner

from quantlab import paper
from quantlab.cli import app


def test_forward_momentum_and_next_open_accounting(tmp_path):
    bars = list(paper.demo_bars())
    states, _ = paper.simulate(tmp_path, bars)
    assert states[0].bar.ts > paper.CANDIDATE.at.date()
    assert not states[0].signals and not states[1].signals
    assert states[2].signals[0].direction == "long"
    assert not states[2].fills
    fill = states[3].fills[0]
    assert fill.decision_ts == bars[2].ts
    assert fill.fill_ts == bars[3].ts
    assert fill.fill_price == 104.5
    units = 10_000 / 104
    fee = units * 104.5 * 0.0005
    assert states[3].quantity == pytest.approx(units)
    assert states[3].costs == pytest.approx(fee)
    assert states[3].cash == pytest.approx(10_000 - units * 104.5 - fee)
    assert states[3].equity == pytest.approx(10_000 + units * (103 - 104.5) - fee)
    assert all(r.decision_ts < r.fill_ts == s.bar.ts for s in states for r in s.fills)
    assert states[-1].pending
    changed = [replace(b, close=b.close + 10, high=b.high + 10) for b in bars[6:]]
    other, _ = paper.simulate(tmp_path / "other", bars[:6] + changed)
    assert other[:6] == states[:6]
    assert other[6].signals != states[6].signals
    assert other[6].fills == states[6].fills


def test_resume_after_interruption_and_replay(tmp_path):
    bars = list(paper.demo_bars())
    expected = paper.simulate(tmp_path / "batch", bars)

    def interrupted():
        yield from bars[:6]
        raise InterruptedError

    with pytest.raises(InterruptedError):
        paper.simulate(tmp_path, interrupted())
    assert paper.simulate(tmp_path, bars[5:]) == expected
    assert paper.simulate(tmp_path, bars) == expected
    result = paper.report(*expected)
    assert "pozycja 0.000000, gotówka 0.000000, koszty 0.000000" in result
    assert "max |Δ kapitału| 0.000000, realizacje zgodne" in result


def test_gap_stops_before_fill_and_late_correction_is_audited_once(tmp_path):
    bars = list(paper.demo_bars())
    with pytest.raises(ValueError, match="Expected session"):
        paper.simulate(tmp_path, [*bars[:3], bars[4]])
    states, _ = paper.simulate(tmp_path, [])
    assert len(states) == 3 and states[-1].pending
    corrected = replace(bars[1], close=100.75)
    actual, count = paper.simulate(tmp_path, [corrected, corrected, *bars[3:]])
    assert count == 1
    assert actual == paper.simulate(tmp_path / "batch", bars)[0]
    with closing(sqlite3.connect(tmp_path / "journal.sqlite3")) as db:
        row = db.execute("SELECT * FROM corrections").fetchone()
        assert row[:4] == (paper.VERSION, "SYN", str(bars[1].ts), str(bars[2].ts))
        assert json.loads(row[4]) == corrected.to_json()


def test_registration_and_source_boundary(tmp_path, monkeypatch):
    first = next(iter(paper.demo_bars()))
    with pytest.raises(ValueError, match="Expected session"):
        paper.simulate(tmp_path, [replace(first, ts=paper.CANDIDATE.at.date())])
    with pytest.raises(ValueError, match="synthetic"):
        paper.simulate(tmp_path, [replace(first, source="tiingo")])
    paper.simulate(tmp_path, [first])
    monkeypatch.setattr(paper, "BPS", 10)
    with pytest.raises(ValueError, match="Frozen experiment"):
        paper.simulate(tmp_path, [first])
    monkeypatch.setattr(paper, "VERSION", "demo_paper_v2")
    assert paper.simulate(tmp_path, []) == ([], 0)


def test_cli_is_offline_and_isolated(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name in ("config/holdout", "results", "data"):
        path = tmp_path / name
        path.mkdir(parents=True)
        (path / "sentinel").write_bytes(b"untouched")

    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network or research data access")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    original_open = Path.open

    def guarded_open(path, *args, **kwargs):
        if any(
            root in path.absolute().parents
            for root in (tmp_path / "config", tmp_path / "data", tmp_path / "results")
        ):
            forbidden()
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded_open)
    runner = CliRunner()
    partial = runner.invoke(app, ["paper-demo", "--sessions", "6"])
    assert partial.exit_code == 0 and "sesje: 6" in partial.output
    result = runner.invoke(app, ["paper-demo"])
    assert result.exit_code == 0
    assert "SYMULACJA offline" in result.output and "sesje: 12" in result.output
    assert "realizacje zgodne" in result.output
    assert runner.invoke(app, ["paper-demo"]).output == result.output
    for name in ("config/holdout", "results", "data"):
        path = tmp_path / name
        assert list(path.iterdir()) == [path / "sentinel"]
        with original_open(path / "sentinel", "rb") as stream:
            assert stream.read() == b"untouched"
