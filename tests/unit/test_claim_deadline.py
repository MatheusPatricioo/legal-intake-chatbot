from datetime import date

import pytest

from legal_intake_chatbot.domain.claim_deadline import ClaimDeadline, DeadlineRule


@pytest.mark.parametrize(
    ("rule", "last_day"),
    [
        (DeadlineRule.ONLINE_PURCHASE_RETURN, date(2026, 12, 8)),
        (DeadlineRule.NON_DURABLE_PRODUCT_DEFECT, date(2026, 12, 31)),
        (DeadlineRule.DURABLE_PRODUCT_DEFECT, date(2027, 3, 1)),
    ],
)
def test_last_day_to_complain_follows_the_rule(rule: DeadlineRule, last_day: date) -> None:
    assert ClaimDeadline(rule, started_on=date(2026, 12, 1)).last_day == last_day


def test_consumer_can_still_complain_on_the_last_day() -> None:
    deadline = ClaimDeadline(DeadlineRule.ONLINE_PURCHASE_RETURN, started_on=date(2026, 12, 1))

    assert not deadline.has_expired_on(date(2026, 12, 8))


def test_deadline_expires_the_day_after_the_last_one() -> None:
    deadline = ClaimDeadline(DeadlineRule.ONLINE_PURCHASE_RETURN, started_on=date(2026, 12, 1))

    assert deadline.has_expired_on(date(2026, 12, 9))


@pytest.mark.parametrize(
    ("contract_end", "last_day"),
    [
        (date(2026, 11, 30), date(2028, 11, 30)),
        (date(2028, 2, 29), date(2030, 3, 1)),
    ],
)
def test_worker_has_two_years_after_the_contract_ends(contract_end: date, last_day: date) -> None:
    assert ClaimDeadline(DeadlineRule.LABOR_LAWSUIT, contract_end).last_day == last_day
