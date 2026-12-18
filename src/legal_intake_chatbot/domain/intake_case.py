from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class ClaimCategory(StrEnum):
    IMPROPER_CHARGE = "improper_charge"
    DEFECTIVE_PRODUCT = "defective_product"
    UNDELIVERED_ORDER = "undelivered_order"
    UNDUE_CREDIT_LISTING = "undue_credit_listing"
    FLIGHT_PROBLEM = "flight_problem"
    LABOR = "labor"
    OTHER = "other"


@dataclass(frozen=True)
class IntakeCase:
    """What the legal team receives: one per conversation."""

    conversation_id: str
    category: ClaimCategory
    summary: str
    registered_at: datetime

    def __post_init__(self) -> None:
        if not self.summary.strip():
            raise ValueError("the case needs a summary")
