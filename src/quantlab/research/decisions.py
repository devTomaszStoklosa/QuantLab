"""Append-only researcher decisions, independent of regenerated run directories."""

from datetime import datetime
from pathlib import Path
from typing import Literal, Self

import pyarrow.parquet as pq
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from quantlab.reporting.results_store import REGISTRY_FILE, RUN_FILE, SCHEMA_VERSION

Kind = Literal["archive", "monitor", "research_further", "paper_candidate", "data_review"]


class Decision(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_min_length=1, frozen=True
    )
    schemaVersion: Literal[1] = 1
    hypothesis: str = Field(pattern=r"^[A-Za-z0-9_]+$")
    runId: str
    version: int = Field(ge=1)
    previous: int = Field(ge=0)
    author: str
    at: datetime
    reason: str
    kind: Kind
    condition: str | None = None
    idea: str | None = None

    @model_validator(mode="after")
    def check_fields(self) -> Self:
        if self.version != self.previous + 1:
            raise ValueError("Invalid predecessor")
        if self.at.utcoffset() is None or self.at.utcoffset():
            raise ValueError("UTC timestamp required")
        if self.kind == "monitor" and not self.condition:
            raise ValueError("monitor requires --condition")
        if self.kind == "research_further" and (not self.idea or self.idea == self.hypothesis):
            raise ValueError("research_further requires --idea referencing another hypothesis")
        return self


_HISTORY = TypeAdapter(list[Decision])


def history(store: Path, name: str) -> list[Decision]:
    path = store / "decisions" / f"{name}.json"
    if not path.exists():
        return []
    entries = _HISTORY.validate_json(path.read_bytes())
    for version, entry in enumerate(entries, 1):
        if entry.hypothesis != name or entry.version != version:
            raise ValueError("Broken decision history")
    return entries


def append_decision(store: Path, entry: Decision, *, check: bool = False) -> None:
    name = entry.hypothesis
    directory = store / "decisions"
    directory.mkdir(exist_ok=True)
    path = directory / f"{name}.json"
    # Exclusive creation serializes writers. Readers only see complete snapshots.
    pending = path.with_suffix(".pending")
    try:
        stream = pending.open("xb")
    except FileExistsError as exc:
        raise ValueError("Decision write in progress") from exc
    published = False
    try:
        with stream:
            entries = history(store, name)
            if entry.previous != len(entries):
                raise ValueError(f"Version conflict: expected --previous {len(entries)}")
            registry = pq.read_table(store / REGISTRY_FILE).to_pylist()
            known = {
                r["hypothesis"]: r["has_run"]
                for r in registry
                if r["schema_version"] == SCHEMA_VERSION
            }
            if not known.get(name) or (entry.idea and entry.idea not in known):
                raise ValueError("Unknown hypothesis, idea or missing run")
            [run] = pq.read_table(store / name / RUN_FILE).to_pylist()
            if (run["hypothesis"], run["run_id"], run["schema_version"]) != (
                name,
                entry.runId,
                SCHEMA_VERSION,
            ):
                raise ValueError("Result reference does not match the stored run")
            if check:
                return
            stream.write(_HISTORY.dump_json([*entries, entry], indent=2))
        pending.replace(path)
        published = True
    finally:
        if not published:
            pending.unlink(missing_ok=True)
