from collections.abc import Callable
from datetime import date, datetime

from google.adk.tools.tool_context import ToolContext

from legal_intake_chatbot.application.register_case import RegisterCase
from legal_intake_chatbot.domain.claim_deadline import ClaimDeadline, DeadlineRule
from legal_intake_chatbot.domain.intake_case import ClaimCategory

CASE_SAVED = "case_saved"
"""In the session state: whether this conversation already has a saved case."""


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
            category: One of:
                undue_credit_listing: nome negativado, sujo, no Serasa ou SPC, even when the
                    debt is paid or unknown;
                improper_charge: cobrança em dobro ou de algo não contratado;
                defective_product: produto com defeito;
                undelivered_order: compra que não chegou;
                flight_problem: voo cancelado ou atrasado, mala perdida;
                labor: problema com o empregador, rescisão, hora extra;
                other: nenhuma das anteriores.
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
        tool_context.state[CASE_SAVED] = True
        if category == ClaimCategory.DEFECTIVE_PRODUCT:
            return {
                "status": "ok",
                "next_step": "use check_deadline agora e diga a data final à pessoa",
            }
        return {"status": "ok"}

    def check_deadline(self, rule: str, started_on: str) -> dict[str, object]:
        """Computes the last day to complain about a defective product or to return an online
        purchase. Useless for any other problem. Never compute the date yourself.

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
