"""Compares what the agent did in each example conversation with what it should have done."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TriageExample:
    name: str
    messages: tuple[str, ...]
    expected_category: str | None
    """None when there is nothing to save yet: the agent should keep asking."""
    expected_deadline: str | None
    """The last day to complain, DD/MM/YYYY, when the agent should tell it."""


@dataclass(frozen=True)
class TriageOutcome:
    saved_category: str | None
    replies: tuple[str, ...]


def mistakes_in(example: TriageExample, outcome: TriageOutcome) -> list[str]:
    mistakes: list[str] = []
    if outcome.saved_category != example.expected_category:
        mistakes.append(f"saved {outcome.saved_category}, expected {example.expected_category}")
    if example.expected_deadline and example.expected_deadline not in " ".join(outcome.replies):
        mistakes.append(f"did not tell the deadline {example.expected_deadline}")
    return mistakes
