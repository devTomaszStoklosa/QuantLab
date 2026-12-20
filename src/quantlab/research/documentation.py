"""Read manual research closures without running a study or opening a holdout."""

import re
from dataclasses import dataclass
from pathlib import Path

from quantlab.research.hypothesis import concluded_status
from quantlab.validation.holdout import holdout_passed, read_holdout_record

_ENTRY = re.compile(r"\d{4}-\d{2}-\d{2} — ([A-Za-z0-9_]+)\b")
_MARKER = re.compile(r"<!-- closure (\w+) ([0-9a-f]{40}) (passed|failed|unknown) (\w+) -->")
_GATES = {"passed": True, "failed": False, "unknown": None}


@dataclass(frozen=True)
class Documentation:
    entries: int
    problem: str | None


def log_entries(path: Path) -> dict[str, list[str]]:
    entries: dict[str, list[str]] = {}
    if path.exists():
        for section in re.split(r"(?m)^## ", path.read_text(encoding="utf-8"))[1:]:
            if match := _ENTRY.match(section):
                entries.setdefault(match[1], []).append(section)
    return entries


def _filled(value: str) -> bool:
    value = value.strip(" \n_*-…<>.").lower()
    return (
        bool(value)
        and value not in {"todo", "tbd", "po otwarciu holdoutu"}
        and ("do uzupełnienia" not in value)
    )


def closure_problem(
    name: str, entries: list[str], path: Path, stored_gate: str | None
) -> str | None:
    try:
        record = read_holdout_record(path)
    except (ValueError, OSError):
        return "invalid opening record"
    if record.hypothesis != name:
        return "opening record belongs to another hypothesis"
    markers = [
        (entry, marker)
        for entry in entries
        for marker in re.finditer(r"(?m)^<!-- closure\b.*$", entry)
    ]
    if not markers:
        return "observations only: missing closure" if entries else "missing research-log entry"
    if len(markers) > 1:
        return "multiple closure markers"
    entry, marker = markers[0]
    match = _MARKER.fullmatch(marker[0])
    if not match:
        return "invalid closure marker"
    hypothesis, commit, gate, status = match.groups()
    if hypothesis != name or commit != record.opened_at_commit:
        return "closure does not match opening record"
    if stored_gate and gate != stored_gate:
        return "in-sample gate conflicts with stored run"
    expected = concluded_status(_GATES[gate], holdout_passed(record.verdict))
    if status != expected:
        return f"expected final status {expected}"
    body = entry[marker.end() :].strip()
    # The original eight conclusions have a status heading followed by the rationale.
    if heading := re.match(r"\*\*Wniosek: `(\w+)`\.\*\*\s*", body):
        if heading[1] != status:
            return "conflicting final status"
        body = "Uzasadnienie: " + body[heading.end() :]
    rationale, separator, action = body.partition("\nCo dalej:")
    if not rationale.startswith("Uzasadnienie:") or not _filled(
        rationale.removeprefix("Uzasadnienie:")
    ):
        return "missing Uzasadnienie"
    if not separator or not _filled(action.split("\n\n---")[0]):
        return "missing Co dalej"
    return None
