"""Publish the read-only research queue alongside the registry."""

import json
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path

import pyarrow.parquet as pq

from quantlab.reporting.results_store import REGISTRY_FILE, RUN_FILE, RegistryRow
from quantlab.research.plan import RepositoryState, build_plan

OVERVIEW_VERSION = 1


def overview_rows(rows: list[RegistryRow], state: RepositoryState) -> list[dict]:
    steps = {step.key: step for step in build_plan(state)}
    hypotheses = {h.hypothesis: h for h in state.hypotheses}
    result = []
    for row in rows:
        h = hypotheses[row.hypothesis]
        actions = []
        train = steps[f"train:{h.hypothesis}"]
        data = "ready"
        if h.audit_error:
            data = "audit_required"
        elif not h.source:
            data = "missing_universe"
        elif train.state == "blocked":
            data = "blocked"

        for kind in ("universe", "review", "train", "holdout", "commit", "log"):
            shared = kind in ("universe", "review")
            if shared and train.state == "done":
                continue
            step = steps.get(f"{kind}:{h.universe if shared else h.hypothesis}")
            if not step or step.state == "done":
                continue
            code = kind
            if kind == "train":
                code = (
                    data
                    if data != "ready"
                    else ("stale_training" if h.stored else "missing_training")
                )
            elif kind == "log" and h.record:
                code = "missing_conclusion"
            actions.append(
                {
                    "code": code,
                    "state": step.state,
                    "title": step.title,
                    "reason": "Opening record is not committed"
                    if kind == "commit" and h.record
                    else step.reason,
                    "step": kind,
                }
            )
        result.append(
            {
                "id": h.hypothesis,
                "market": row.universe,
                "strategy": row.strategy,
                "stage": actions[0]["step"] if actions else "closed",
                "verdict": row.status,
                "data": data,
                "actions": actions,
            }
        )
    return result


def summaries(items: list[dict]) -> list[dict]:
    """Count each hypothesis once for each available filter combination."""
    groups = {("", ""): []}
    for item in items:
        for market in ("", item["market"]):
            for strategy in ("", item["strategy"]):
                groups.setdefault((market, strategy), []).append(item)
    return [
        {
            "market": market,
            "strategy": strategy,
            "total": len(rows),
            "blocked": sum(any(a["state"] == "blocked" for a in row["actions"]) for row in rows),
            **{key: Counter(row[key] for row in rows) for key in ("stage", "verdict", "data")},
        }
        for (market, strategy), rows in groups.items()
    ]


def write_overview(
    store: Path, rows: list[RegistryRow], state: RepositoryState, now: datetime
) -> None:
    items = overview_rows(rows, state)
    sources = set()
    for row in rows:
        if row.has_run:
            run = pq.read_table(store / row.hypothesis / RUN_FILE, columns=["data_source"])
            sources.update(run["data_source"][0].as_py().split(","))
    snapshot = {
        "schemaVersion": OVERVIEW_VERSION,
        "generatedAt": now.isoformat(),
        "registryHash": sha256((store / REGISTRY_FILE).read_bytes()).hexdigest(),
        "source": ", ".join(sorted(sources)) or "registry",
        "synthetic": "synthetic" in sources,
        "total": len(items),
        "summaries": summaries(items),
        "items": items,
    }
    snapshot["dataVersion"] = sha256(json.dumps(snapshot, sort_keys=True).encode()).hexdigest()
    staging = store / ".overview.json.new"
    staging.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    staging.replace(store / "overview.json")
