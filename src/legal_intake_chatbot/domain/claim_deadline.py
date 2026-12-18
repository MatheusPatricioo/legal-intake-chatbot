"""How long a person has to complain. Dates are computed here, never by the language model."""

from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum


class DeadlineRule(StrEnum):
    ONLINE_PURCHASE_RETURN = "online_purchase_return"
    NON_DURABLE_PRODUCT_DEFECT = "non_durable_product_defect"
    DURABLE_PRODUCT_DEFECT = "durable_product_defect"
    LABOR_LAWSUIT = "labor_lawsuit"


DAYS_TO_COMPLAIN = {
    DeadlineRule.ONLINE_PURCHASE_RETURN: 7,
    DeadlineRule.NON_DURABLE_PRODUCT_DEFECT: 30,
    DeadlineRule.DURABLE_PRODUCT_DEFECT: 90,
}
YEARS_FOR_A_LABOR_LAWSUIT = 2
LEGAL_BASIS = {
    DeadlineRule.ONLINE_PURCHASE_RETURN: "CDC, art. 49",
    DeadlineRule.NON_DURABLE_PRODUCT_DEFECT: "CDC, art. 26, I",
    DeadlineRule.DURABLE_PRODUCT_DEFECT: "CDC, art. 26, II",
    DeadlineRule.LABOR_LAWSUIT: "Constituição, art. 7º, XXIX",
}


@dataclass(frozen=True)
class ClaimDeadline:
    rule: DeadlineRule
    started_on: date
    """The delivery, the day a later defect was noticed or the end of the work contract."""

    @property
    def last_day(self) -> date:
        if self.rule is DeadlineRule.LABOR_LAWSUIT:
            return _same_day_after(YEARS_FOR_A_LABOR_LAWSUIT, self.started_on)
        return self.started_on + timedelta(days=DAYS_TO_COMPLAIN[self.rule])

    @property
    def legal_basis(self) -> str:
        return LEGAL_BASIS[self.rule]

    def has_expired_on(self, day: date) -> bool:
        return day > self.last_day


def _same_day_after(years: int, day: date) -> date:
    """Civil Code, art. 132, paragraph 3: a missing February 29 becomes the next day."""
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return date(day.year + years, 3, 1)
