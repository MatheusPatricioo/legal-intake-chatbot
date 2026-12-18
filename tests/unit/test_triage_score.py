from dataclasses import replace

import pytest

from evals.triage_score import TriageExample, TriageOutcome, mistakes_in


@pytest.fixture
def broken_fridge() -> TriageExample:
    return TriageExample("broken_fridge", ("Parou",), "defective_product", "01/03/2027")


@pytest.fixture
def right_outcome() -> TriageOutcome:
    return TriageOutcome("defective_product", ("Você tem até 01/03/2027.",))


def test_right_triage_has_no_mistakes(
    broken_fridge: TriageExample, right_outcome: TriageOutcome
) -> None:
    assert mistakes_in(broken_fridge, right_outcome) == []


def test_case_never_saved_is_a_mistake(
    broken_fridge: TriageExample, right_outcome: TriageOutcome
) -> None:
    outcome = replace(right_outcome, saved_category=None)

    assert mistakes_in(broken_fridge, outcome) == ["saved None, expected defective_product"]


def test_deadline_never_told_is_a_mistake(
    broken_fridge: TriageExample, right_outcome: TriageOutcome
) -> None:
    outcome = replace(right_outcome, replies=("Registrei o caso.",))

    assert mistakes_in(broken_fridge, outcome) == ["did not tell the deadline 01/03/2027"]
