"""How long a consumer has to complain. Dates are computed here, never by the language model."""

from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum


class DeadlineRule(StrEnum):
    ONLINE_PURCHASE_RETURN = "online_purchase_return"
    NON_DURABLE_PRODUCT_DEFECT = "non_durable_product_defect"
    DURABLE_PRODUCT_DEFECT = "durable_product_defect"


DAYS_TO_COMPLAIN = {
    DeadlineRule.ONLINE_PURCHASE_RETURN: 7,
    DeadlineRule.NON_DURABLE_PRODUCT_DEFECT: 30,
    DeadlineRule.DURABLE_PRODUCT_DEFECT: 90,
}
LEGAL_BASIS = {
    DeadlineRule.ONLINE_PURCHASE_RETURN: "CDC, art. 49",
    DeadlineRule.NON_DURABLE_PRODUCT_DEFECT: "CDC, art. 26, I",
    DeadlineRule.DURABLE_PRODUCT_DEFECT: "CDC, art. 26, II",
}


@dataclass(frozen=True)
class ClaimDeadline:
    rule: DeadlineRule
    started_on: date
    """The delivery or, for a defect that only showed up later, the day it was noticed."""

    @property
    def last_day(self) -> date:
        return self.started_on + timedelta(days=DAYS_TO_COMPLAIN[self.rule])

    @property
    def legal_basis(self) -> str:
        return LEGAL_BASIS[self.rule]

    def has_expired_on(self, day: date) -> bool:
        return day > self.last_day
