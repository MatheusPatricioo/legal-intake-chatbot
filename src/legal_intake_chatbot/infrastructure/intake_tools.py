from collections.abc import Callable
from datetime import date, datetime

from google.adk.tools.tool_context import ToolContext

from legal_intake_chatbot.application.register_case import RegisterCase
from legal_intake_chatbot.domain.claim_deadline import ClaimDeadline, DeadlineRule
from legal_intake_chatbot.domain.intake_case import ClaimCategory


class IntakeTools:
    """What the model may do. ADK shows it the signature and docstring of each method.

    Nothing the model sends is trusted: a bad value comes back as an error it can correct.
    """

    def __init__(self, register_case: RegisterCase, current_time: Callable[[], datetime]) -> None:
        self._register_case = register_case
        self._current_time = current_time

    async def save_case(
        self, category: str, summary: str, tool_context: ToolContext
    ) -> dict[str, object]:
        """Saves the consumer's case for the legal team. Call it again to correct the case.

        Args:
            category: One of improper_charge, defective_product, undelivered_order,
                undue_credit_listing, flight_problem, labor, other.
            summary: What happened, with which company and when, in Portuguese, without
                name, CPF, phone or e-mail.
        """
        try:
            # The conversation comes from the session, so the model cannot touch another one.
            await self._register_case.execute(
                tool_context.session.id, ClaimCategory(category), summary
            )
        except ValueError as error:
            return _error(f"{error}. Valid categories: {', '.join(ClaimCategory)}")
        return {"status": "ok"}

    def check_deadline(self, rule: str, started_on: str) -> dict[str, object]:
        """Computes the last day the consumer has to complain. Never compute it yourself.

        Args:
            rule: One of online_purchase_return (changed their mind about an online purchase),
                non_durable_product_defect (food, cosmetics), durable_product_defect
                (phone, appliance, furniture).
            started_on: Delivery date or, if the defect showed up later, the day it was
                noticed, as YYYY-MM-DD.
        """
        try:
            deadline = ClaimDeadline(DeadlineRule(rule), date.fromisoformat(started_on))
        except ValueError as error:
            return _error(f"{error}. Valid rules: {', '.join(DeadlineRule)}")
        return {
            "status": "ok",
            "last_day": deadline.last_day.strftime("%d/%m/%Y"),
            "expired": deadline.has_expired_on(self._current_time().date()),
            "legal_basis": deadline.legal_basis,
        }


def _error(message: str) -> dict[str, object]:
    return {"status": "error", "message": message}
