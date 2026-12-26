"""Offline reports from a single results-store snapshot (q21)."""

import csv
import json
import math
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path
from uuid import UUID

import pyarrow.parquet as pq

from quantlab.reporting.narrative import pct, ratio
from quantlab.reporting.results_store import REGISTRY_FILE, RUN_FILE, SCHEMA_VERSION
from quantlab.reporting.tear_sheet import _table
from quantlab.research.decisions import Decision, history


@dataclass
class Snapshot:
    registry: dict
    run: dict
    costs: list[dict]
    regimes: list[dict]
    diagnostics: list[dict]
    decisions: list[Decision]


def _matches(left, right):
    if isinstance(left, float) and isinstance(right, float):
        return math.isclose(left, right, rel_tol=1e-12, abs_tol=1e-14)
    return left == right


def snapshot(store: Path, name: str) -> Snapshot:
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError("Invalid hypothesis")
    folder = store / name
    registry = store / REGISTRY_FILE
    paths = [
        registry,
        folder / RUN_FILE,
        folder / "metrics.parquet",
        folder / "regimes.parquet",
        folder / "diagnostics.parquet",
    ]

    def versions():
        return [(st.st_ino, st.st_size, st.st_mtime_ns) for st in map(Path.stat, paths)]

    before = versions()
    rows, runs, costs, regimes, diagnostics = [pq.read_table(p).to_pylist() for p in paths]
    decisions = history(store, name)
    if before != versions():
        raise ValueError("Store changed during read")
    [row] = [r for r in rows if r["hypothesis"] == name and r["has_run"]]
    [run] = runs
    [primary] = [m for m in costs if m["primary"]]
    comparison = json.loads(row["comparison"])
    training = comparison["training"]
    expected = {
        "runId": run["run_id"],
        "source": run["data_source"],
        "costModel": run["cost_model"],
        "start": str(run["start"]),
        "end": str(run["end"]),
        "pValue": run["permutation_p_value"],
        "cagr": primary["cagr"],
        "sharpe": primary["sharpe"],
        "maxDrawdown": primary["max_drawdown"],
    }
    if (
        row["schema_version"] != SCHEMA_VERSION
        or run["schema_version"] != SCHEMA_VERSION
        or any(run[k] != row[k] for k in ("hypothesis", "strategy", "universe", "cost_model"))
        or primary["cost_model"] != run["cost_model"]
        or any(not _matches(training[k], v) for k, v in expected.items())
        or row["training_start"] != run["start"]
        or row["training_end"] != run["end"]
        or training["status"] != row["status"]
        or bool(comparison["holdout"]) != bool(row["holdout_opened_at"])
    ):
        raise ValueError("Registry and run disagree")
    if holdout := comparison["holdout"]:
        opened = {
            "status": row["holdout_verdict"],
            "start": str(row["holdout_start"]),
            "end": str(row["holdout_end"]),
            "costModel": row["holdout_cost_model"],
            "cagr": row["holdout_cagr"],
            "sharpe": row["holdout_sharpe"],
            "maxDrawdown": row["holdout_max_drawdown"],
            "pValue": row["holdout_p_value"],
        }
        if any(not _matches(holdout[k], v) for k, v in opened.items()):
            raise ValueError("Inconsistent holdout record")
    return Snapshot(row, run, costs, regimes, diagnostics, decisions)


STATUS = {
    "testing": "w trakcie testów",
    "confirmed": "potwierdzona",
    "rejected": "odrzucona",
    "inconclusive": "brak rozstrzygnięcia",
}
METRICS = {"cagr": "CAGR", "sharpe": "Sharpe", "max_drawdown": "Maksymalne obsunięcie"}
STYLE = """
@page{size:A4;margin:16mm}
body{max-width:780px;margin:auto;padding:2rem;color:#153245;font:15px/1.45 system-ui;overflow-wrap:anywhere}
h1{font-size:24px;border-top:5px solid #08786d;padding-top:12px}
h2{font-size:17px;color:#07695e;break-after:avoid}
table{width:100%;border-collapse:collapse;table-layout:fixed}
td,th{padding:5px;border-bottom:1px solid #cbd9de;text-align:left}
.num{text-align:right}tr{break-inside:avoid}
@media print{body{padding:0;font-size:10pt}h1{font-size:16pt}h2{font-size:12pt}}
"""


def safe_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def export(s: Snapshot, profile: str, output: Path, *, public: bool) -> Path:
    if profile not in ("executive", "research", "audit"):
        raise ValueError("Expected executive, research or audit")
    run, row = s.run, s.registry
    name = run["hypothesis"]
    source = run["data_source"]
    synthetic = "synthetic" in source.lower() or name.startswith("demo_")
    label = "Dane syntetyczne" if synthetic else "Dane historyczne"
    current = s.decisions[-1] if s.decisions else None
    if current and current.runId != run["run_id"]:
        current = None
    decision = f"v{current.version} · {current.kind}" if current else "brak decyzji dla przebiegu"
    # Public fields are constructed here, never by filtering rendered local text.
    fields = {
        "data": label,
        "hypothesis": name,
        "run_id": str(UUID(run["run_id"])),
        "schema": SCHEMA_VERSION,
        "start": run["start"],
        "end": run["end"],
        "status": STATUS[row["status"]],
        "decision": decision,
    }
    fields.update(holdout_start=row["holdout_start"], holdout_end=row["holdout_end"])
    if not public:
        fields.update(commit=run["git_sha"], source=source)
    opened = row["holdout_opened_at"] is not None
    holdout = STATUS[row["holdout_verdict"]] if opened else "zamknięty (sealed)"
    fields["holdout"] = holdout
    [main] = [m for m in s.costs if m["primary"]]
    values = []
    for key, title in METRICS.items():
        fmt = ratio if key == "sharpe" else pct
        fields[key] = main[key]
        fields["holdout_" + key] = row["holdout_" + key] if opened else None
        values.append([title, fmt(main[key]), fmt(fields["holdout_" + key]) if opened else "—"])
    parts = [
        '<!doctype html><html lang="pl"><meta charset="utf-8"><title>QuantLab</title>',
        f"<style>{STYLE}</style><body><b>QuantLab · {profile} · {label}</b>",
        f"<h1>{escape(name[:96])}</h1>",
        f"<p>Hipoteza {fields['status']}. Holdout — {holdout}. Decyzja — {decision}.</p>",
        f"<p>Trening {run['start']} – {run['end']} · Holdout {row['holdout_start']} – {row['holdout_end']}</p>",
        _table(["Wynik netto", "Trening", "Holdout"], values),
        f"<p>Przebieg {fields['run_id']} · schemat {SCHEMA_VERSION}</p>",
    ]

    def section(title, text):
        parts.append(f"<h2>{escape(title)}</h2><p>{escape(str(text))}</p>")

    if not public:
        section("Pochodzenie", f"{source[:100]} · {run['git_sha'][:48]}")
        if current:
            section("Uzasadnienie", current.reason[:240])
    if run["in_sample_passed"] is False:
        section("Ostrzeżenie", "Nie spełniono kryterium walidacji na treningu.")
    if s.decisions and not current:
        section("Ostrzeżenie", "Ostatnia decyzja dotyczy innego przebiegu.")
    if opened and "select" in row["strategy"]:
        selection = json.loads(row["comparison"])["holdout"].get("selection")
        if selection is None:
            section("Ograniczenie", "Brak zapisu wyboru parametru holdoutu (#106).")
        elif not public:
            section(
                "Lookback w holdoucie",
                ", ".join(
                    f"{item['year']}: {item['chosen'] or 'brak pozycji'}" for item in selection
                )
                or "Brak decyzji.",
            )
    if profile != "executive":
        fields.update(
            cost_sharpe_difference=run["cost_sharpe_difference"],
            cpcv_median_sharpe=run["cpcv_median_sharpe"],
            walk_forward_passed=run["walk_forward_passed"],
        )
        section(
            "Walidacja",
            f"Walk-forward: {run['walk_forward_positive_windows']} dodatnich okien z {run['walk_forward_windows_with_sharpe']}. CPCV (mediana Sharpe): {ratio(run['cpcv_median_sharpe'])}.",
        )
        fields["p_value"] = run["permutation_p_value"]
        section("Test permutacyjny", fields["p_value"] if fields["p_value"] is not None else "n/a")
        section("Koszty", f"Różnica Sharpe: {ratio(run['cost_sharpe_difference'])}")
        if not public:
            parts.append(
                _table(
                    ["Model", "Sharpe", "CAGR"],
                    [
                        [escape(m["cost_model"]), ratio(m["sharpe"]), pct(m["cagr"])]
                        for m in s.costs
                    ],
                )
            )
        comparison = json.loads(row["comparison"])
        for partition in ("training", "holdout"):
            item = comparison[partition]
            if not item:
                continue
            benchmarks = item.get("benchmarks", [])
            section(
                "Benchmark · " + partition, "Eksploracyjny" if benchmarks else "Brak benchmarku"
            )
            for i, b in enumerate(benchmarks, 1):
                title = f"Wariant {i}" if public else b.get("definition", "Benchmark")
                active = b.get("active")
                if active is not None and type(active) not in (int, float):
                    raise ValueError("Invalid benchmark")
                fields[f"{partition}_benchmark_{i}_active"] = active
                section(
                    title,
                    "Aktywny zwrot: " + pct(active)
                    if active is not None
                    else ("n/a" if public else b.get("reason", "n/a")),
                )
        parts.append(
            _table(
                ["Reżim", "Dni", "Sharpe"],
                [
                    [
                        r["regime"]
                        if r["regime"] in ("low", "medium", "high", "undefined")
                        else "—",
                        str(int(r["days"])),
                        ratio(r["sharpe"]),
                    ]
                    for r in s.regimes
                ],
            )
        )
    if profile == "audit" and public:
        section("Eksport publiczny", "Pominięto parametry, diagnostykę i historię decyzji.")
    if profile == "audit" and not public:
        section("Parametry", run["strategy_params"])
        section("Diagnostyka i wyjątki", json.dumps(s.diagnostics, ensure_ascii=False))
        section("Historia decyzji", " · ".join(d.model_dump_json() for d in s.decisions) or "Brak")
        if opened:
            section("Commit otwarcia", row["holdout_opened_at_commit"])
    parts.append("</body></html>")
    output.mkdir(parents=True, exist_ok=True)
    base = output / f"{name}-{profile}-{'public' if public else 'local'}"
    with base.with_suffix(".csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        writer.writerow(map(safe_cell, fields.values()))
    path = base.with_suffix(".html")
    path.write_text("\n".join(parts), encoding="utf-8")
    return path
