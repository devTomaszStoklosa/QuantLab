"""Synthetic review events never require a GitHub account or market data."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from quantlab.research.review import Event, Review, replay

DEMO = Path(__file__).resolve().parents[1] / "docs/specs/q24-research-review/demo.json"
DRAFT = Event(actor="anna", action="draft", version=1, commit="a" * 40)
SUBMIT = DRAFT.model_copy(update={"action": "submit"})
APPROVE = DRAFT.model_copy(update={"action": "approve", "actor": "jan"})
ARCHIVE = DRAFT.model_copy(update={"action": "archive"})


def team(*events: Event, reviewer: str | None = "jan") -> Review:
    return Review(hypothesis="demo_momentum", author="anna", reviewer=reviewer, events=events)


def test_public_demo_preserves_history_and_resets_approval() -> None:
    review = Review.model_validate_json(DEMO.read_bytes())
    original = review.model_dump()
    assert replay(review) == [
        "draft",
        "in_review",
        "in_review",  # Reader comment
        "changes_requested",
        "draft",
        "in_review",
        "approved",
        "in_review",  # Withdrawal
        "approved",
        "draft",  # New decision
        "in_review",
        "approved",
        "archived",
    ]
    assert review.model_dump() == original
    assert review.events[6].actor == "jan"
    assert review.events[6].version == 1


@pytest.mark.parametrize("actor", ["anna", "ola"])
def test_author_and_reader_cannot_approve(actor: str) -> None:
    with pytest.raises(ValueError, match="cannot approve"):
        replay(team(DRAFT, SUBMIT, APPROVE.model_copy(update={"actor": actor})))


def test_author_cannot_be_designated_reviewer() -> None:
    with pytest.raises(ValueError, match="independent"):
        replay(team(DRAFT, SUBMIT, APPROVE, reviewer="anna"))


def test_solo_can_archive_without_approval() -> None:
    assert replay(team(DRAFT, SUBMIT, ARCHIVE, reviewer=None)) == ["draft", "in_review", "archived"]
    with pytest.raises(ValueError, match="cannot approve"):
        replay(team(DRAFT, SUBMIT, APPROVE, reviewer=None))


def test_changed_material_requires_review_even_at_same_version() -> None:
    revision = DRAFT.model_copy(update={"commit": "b" * 40})
    prefix = (DRAFT, SUBMIT, APPROVE, revision)
    assert replay(team(*prefix))[-1] == "draft"
    with pytest.raises(ValueError, match="cannot archive"):
        replay(team(*prefix, ARCHIVE.model_copy(update={"commit": revision.commit})))
    submit = SUBMIT.model_copy(update={"commit": revision.commit})
    with pytest.raises(ValueError, match="stale evidence"):
        replay(team(*prefix, submit, APPROVE))


@pytest.mark.parametrize(
    "events",
    [
        (SUBMIT,),
        (DRAFT, APPROVE),
        (DRAFT, SUBMIT.model_copy(update={"actor": "jan"})),
        (DRAFT, SUBMIT, ARCHIVE),
        (DRAFT, SUBMIT, APPROVE.model_copy(update={"version": 2})),
        (DRAFT, SUBMIT, APPROVE.model_copy(update={"action": "request_changes"}), APPROVE),
        (DRAFT, SUBMIT, APPROVE, DRAFT.model_copy(update={"action": "withdraw"})),
        (DRAFT, SUBMIT, APPROVE, APPROVE.model_copy(update={"action": "withdraw"}), ARCHIVE),
        (DRAFT, SUBMIT, APPROVE, ARCHIVE, DRAFT.model_copy(update={"commit": "b" * 40})),
        (DRAFT, DRAFT.model_copy(update={"version": 2})),
        (DRAFT.model_copy(update={"version": 2, "commit": "b" * 40}), DRAFT),
    ],
)
def test_invalid_transitions(events: tuple[Event, ...]) -> None:
    with pytest.raises(ValueError, match="Event"):
        replay(team(*events))


@pytest.mark.parametrize("extra", [{"commit": "abc"}, {"version": 0}, {"verdict": "confirmed"}])
def test_event_cannot_omit_identity_or_set_verdict(extra: dict) -> None:
    with pytest.raises(ValidationError):
        Event.model_validate(DRAFT.model_dump() | extra)
