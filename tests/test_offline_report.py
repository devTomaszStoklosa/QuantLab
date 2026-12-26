import csv
import json
from pathlib import Path
from shutil import copytree

import pyarrow.parquet as pq
from typer.testing import CliRunner

from quantlab import cli
from quantlab.reporting.report import export, snapshot
from quantlab.research.decisions import Decision

DEMO = Path("presentation/fixtures/results")


def test_profiles(tmp_path):
    s = snapshot(DEMO, "demo_momentum")
    s.decisions.clear()
    results = []
    for profile in ("executive", "research", "audit"):
        path = export(s, profile, tmp_path, public=False)
        html = path.read_text("utf8")
        with path.with_suffix(".csv").open(encoding="utf-8-sig") as f:
            row = next(csv.DictReader(f))
        assert row["data"] == "Dane syntetyczne" and row["data"] in html
        assert "brak decyzji" in html and "−53.50%" in html
        assert ("buy-hold-v1" in html) == (profile != "executive")
        assert ("Historia decyzji" in html) == (profile == "audit")
        assert "size:A4" in html
        results.append((row["run_id"], row["sharpe"], row["holdout_cagr"]))
    assert len(set(results)) == 1


def test_private_text_and_public_boundary(tmp_path):
    s = snapshot(DEMO, "demo_select")
    s.run["data_source"] = " =SECRET(/private/path)"
    s.decisions.append(
        Decision(
            hypothesis="demo_select",
            runId=s.run["run_id"],
            version=1,
            previous=0,
            author="SECRET",
            at="2026-01-01T00:00:00Z",
            kind="archive",
            reason="<script>Żółć</script>" * 100,
        )
    )
    path = export(s, "audit", tmp_path, public=False)
    html = path.read_text("utf8")
    assert (
        "&lt;script&gt;Żółć" in html
        and "Lookback w holdoucie" in html
        and "2023: 180" in html
        and "v1 · archive" in html
    )
    assert "' =SECRET" in path.with_suffix(".csv").read_text("utf8")
    for profile in ("executive", "research", "audit"):
        path = export(s, profile, tmp_path, public=True)
        for file in (path, path.with_suffix(".csv")):
            text = file.read_text("utf8")
            assert "Dane syntetyczne" in text
            for forbidden in ("SECRET", "/private", "Żółć", "trades", "prices", "strategy_params"):
                assert forbidden not in text


def test_sealed_and_missing(tmp_path):
    s = snapshot(DEMO, "demo_pairs")
    comparison = json.loads(s.registry["comparison"])
    comparison["training"].pop("benchmarks", None)
    s.registry["comparison"] = json.dumps(comparison)
    for m in s.costs:
        m["sharpe"] = None
    html = export(s, "research", tmp_path, public=False).read_text("utf8")
    assert "sealed" in html and "Brak benchmarku" in html and "n/a" in html


def test_cli_refuses_mixed_versions(tmp_path, monkeypatch):
    store = copytree(DEMO, tmp_path / "store")
    monkeypatch.setattr(cli, "_RESULTS_DIR", store)
    args = ["report", "demo_momentum", "--output", str(tmp_path), "--public"]
    runner = CliRunner()
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 0, result.output
    path = store / "demo_momentum/run.parquet"
    table = pq.read_table(path)
    pq.write_table(
        table.set_column(table.schema.get_field_index("run_id"), "run_id", [["stale"]]), path
    )
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 1 and "Brak spójnej migawki" in result.output


def test_legacy_selection_is_not_inferred_from_training(tmp_path):
    s = snapshot(DEMO, "demo_select")
    comparison = json.loads(s.registry["comparison"])
    comparison["holdout"].pop("selection")
    s.registry["comparison"] = json.dumps(comparison)
    html = export(s, "audit", tmp_path, public=False).read_text("utf8")
    assert "#106" in html and "Lookback w holdoucie" not in html
