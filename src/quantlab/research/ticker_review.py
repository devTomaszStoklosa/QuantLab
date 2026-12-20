"""Local issuer decisions for the former S&P 500 members checked by audit-tickers."""

import json
from dataclasses import asdict
from datetime import date
from hashlib import sha256
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from quantlab.core.data.identity import TickerAudit, former_members, member_spans
from quantlab.core.universe import Membership, Universe
from quantlab.validation.holdout import HoldoutConfig


class Scope(BaseModel):
    hypothesis: str
    source: str
    start: date
    training_end: date
    holdout_start: date
    end: date
    rules: int
    universe_hash: str
    exclusions: list[str]
    members: dict[str, list[Membership]]


def scope(config: HoldoutConfig, universe: Universe) -> Scope:
    start, end = config.training_start, config.end
    return Scope(
        hypothesis=config.hypothesis,
        source=universe.source,
        start=start,
        training_end=config.training_end,
        holdout_start=config.start,
        end=end,
        rules=1,
        universe_hash=sha256(universe.model_dump_json().encode()).hexdigest(),
        exclusions=universe.not_in_source,
        members={
            i.id: member_spans(universe, i.id, start, end)
            for i in former_members(universe, start, end)
        },
    )


class TickerFinding(BaseModel):
    reason: Literal["excluded", "no_coverage", "name_review", "match"]
    decision: Literal["pending", "excluded", "same_issuer", "rename", "conflict", "missing"]

    @classmethod
    def from_audit(cls, audit: TickerAudit) -> "TickerFinding":
        if audit.not_in_source:
            return cls(reason="excluded", decision="excluded")
        listing = audit.listing
        if listing is None or (
            (listing.start is None and listing.end is None)
            or (listing.start and listing.start > audit.last_member_day)
            or (listing.end and listing.end < audit.first_member_day)
        ):
            return cls(reason="no_coverage", decision="pending")
        if audit.flags or not listing.start or not listing.end:
            return cls(reason="name_review", decision="pending")
        return cls(reason="match", decision="same_issuer")


class Review(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    evidence_hash: str
    scope: Scope
    findings: dict[str, TickerFinding]
    author: str = ""
    reviewed_on: date | None = None
    rationale: str = ""

    def problem(self, expected: Scope) -> str | None:
        if self.scope != expected or self.findings.keys() != expected.members.keys():
            return "stale or incomplete ticker audit"
        for key, row in self.findings.items():
            if key in expected.exclusions:
                if row.decision != "excluded":
                    return f"{key}: inconsistent exclusion"
            elif row.decision == "conflict":
                return f"{key}: issuer conflict"
            elif row.reason == "no_coverage":
                if row.decision != "missing":
                    return f"{key}: confirm missing coverage"
            elif row.decision not in ("same_issuer", "rename"):
                return f"{key}: issuer review required"
        if (
            not self.author
            or not self.rationale
            or not self.reviewed_on
            or self.reviewed_on > date.today()
        ):
            return "unsigned ticker audit"
        return None


def review_path(store: Path, hypothesis: str) -> Path:
    return store / f"ticker-audit-{hypothesis}.json"


def validate_review(
    store: Path, config: HoldoutConfig, universe: Universe
) -> tuple[Review | None, str | None]:
    if universe.name != "sp500":
        return None, None
    path = review_path(store, config.hypothesis)
    try:
        review = Review.model_validate_json(path.read_bytes())
        problem = review.problem(scope(config, universe))
    except (OSError, ValueError):
        problem = "missing or invalid ticker audit"
    if problem:
        return (
            None,
            f"{problem}. Run uv run quantlab audit-tickers {config.hypothesis} and review {path}",
        )
    return review, None


def write_review(
    store: Path, config: HoldoutConfig, universe: Universe, audits: list[TickerAudit]
) -> Path:
    """Keep decisions only while the issuer metadata and membership scope agree."""
    path = review_path(store, config.hypothesis)
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = Review(
        scope=scope(config, universe),
        evidence_hash=sha256(
            json.dumps(
                [
                    (a.instrument.id, a.index_names, asdict(a.listing) if a.listing else None)
                    for a in audits
                ],
                default=str,
            ).encode()
        ).hexdigest(),
        findings={a.instrument.id: TickerFinding.from_audit(a) for a in audits},
    )
    try:
        previous = Review.model_validate_json(path.read_bytes())
    except (OSError, ValueError):
        previous = None
    if (
        previous is None
        or previous.evidence_hash != draft.evidence_hash
        or previous.scope != draft.scope
        or {k: v.reason for k, v in previous.findings.items()}
        != {k: v.reason for k, v in draft.findings.items()}
    ):
        path.write_text(draft.model_dump_json(indent=2), encoding="utf-8")
    return path
