from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class ClaimArea(StrEnum):
    """Which partner lawyers may take the case."""

    CONSUMER = "consumer"
    LABOR = "labor"
    UNCLEAR = "unclear"


class ClaimCategory(StrEnum):
    UNDUE_CREDIT_LISTING = "undue_credit_listing"
    IMPROPER_CHARGE = "improper_charge"
    BANK_ABUSE = "bank_abuse"
    ABUSIVE_COLLECTION = "abusive_collection"
    DEFECTIVE_PRODUCT = "defective_product"
    UNDELIVERED_ORDER = "undelivered_order"
    FLIGHT_PROBLEM = "flight_problem"
    UNPAID_SEVERANCE = "unpaid_severance"
    UNPAID_WAGES = "unpaid_wages"
    UNREGISTERED_WORK = "unregistered_work"
    UNSAFE_WORK = "unsafe_work"
    WORKPLACE_HARASSMENT = "workplace_harassment"
    OTHER = "other"

    @property
    def area(self) -> ClaimArea:
        if self in LABOR_CATEGORIES:
            return ClaimArea.LABOR
        return ClaimArea.UNCLEAR if self is ClaimCategory.OTHER else ClaimArea.CONSUMER


LABOR_CATEGORIES = frozenset(
    {
        ClaimCategory.UNPAID_SEVERANCE,
        ClaimCategory.UNPAID_WAGES,
        ClaimCategory.UNREGISTERED_WORK,
        ClaimCategory.UNSAFE_WORK,
        ClaimCategory.WORKPLACE_HARASSMENT,
    }
)


@dataclass(frozen=True)
class IntakeCase:
    """What the partner lawyer receives: one per conversation."""

    conversation_id: str
    category: ClaimCategory
    summary: str
    registered_at: datetime

    def __post_init__(self) -> None:
        if not self.summary.strip():
            raise ValueError("the case needs a summary")
