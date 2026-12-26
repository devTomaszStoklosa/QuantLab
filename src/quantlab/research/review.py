"""Replay a synthetic research PR locally, without GitHub or results-store access."""

import argparse
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Login = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]*$")]
State = Literal["draft", "in_review", "changes_requested", "approved", "archived"]


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    actor: Login
    action: Literal[
        "draft", "submit", "comment", "request_changes", "approve", "withdraw", "archive"
    ]
    version: int = Field(strict=True, ge=1)
    commit: str = Field(pattern=r"^[0-9a-f]{40}$")


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    hypothesis: str = Field(pattern=r"^[A-Za-z0-9_]+$")
    author: Login
    reviewer: Login | None  # Explicit null selects solo mode.
    events: tuple[Event, ...] = Field(min_length=1)


def replay(review: Review) -> list[State]:
    """Return the state after each event, or reject the first invalid transition."""
    if review.author == review.reviewer:
        raise ValueError("An independent reviewer is required")

    history: list[State] = []
    current: Event | None = None
    commits: set[str] = set()
    for index, event in enumerate(review.events, 1):
        state = history[-1] if history else None
        author = event.actor == review.author
        reviewer = event.actor == review.reviewer
        error = f"Event {index}: {event.actor} cannot {event.action} from {state}"
        if state == "archived":
            raise ValueError(error)
        if event.action == "draft":
            if (
                not author
                or event.commit in commits
                or (current and event.version < current.version)
            ):
                raise ValueError(error)
            current = event
            commits.add(event.commit)
            history.append("draft")
            continue
        if not current or (event.version, event.commit) != (current.version, current.commit):
            raise ValueError(f"Event {index}: missing or stale evidence")

        match event.action, state:
            case "comment", _ if state is not None:
                history.append(state)
            case "submit", "draft" if author:
                history.append("in_review")
            case "request_changes", "in_review" if reviewer:
                history.append("changes_requested")
            case "approve", "in_review" if reviewer:
                history.append("approved")
            case "withdraw", "approved" if reviewer:
                history.append("in_review")
            case "archive", "approved" if author:
                history.append("archived")
            case "archive", "in_review" if author and review.reviewer is None:
                history.append("archived")
            case _:
                raise ValueError(error)
    return history


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        review = Review.model_validate_json(args.path.read_bytes())
        states = replay(review)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(review.hypothesis, "team" if review.reviewer else "solo")
    for event, state in zip(review.events, states, strict=True):
        print(f"v{event.version} {event.commit} {event.actor} {event.action} -> {state}")


if __name__ == "__main__":
    main()
