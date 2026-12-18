from collections.abc import Callable
from dataclasses import asdict
from datetime import date, datetime

from google.adk.tools.tool_context import ToolContext

from legal_intake_chatbot.application.register_case import RegisterCase
from legal_intake_chatbot.domain.case_report import CaseReport
from legal_intake_chatbot.domain.claim_deadline import ClaimDeadline, DeadlineRule
from legal_intake_chatbot.domain.intake_case import ClaimCategory

CASE_SAVED = "case_saved"
"""In the session state: whether this conversation already has a saved case."""

LAST_DAY = "last_day"
"""In the session state: the deadline check_deadline computed, as DD/MM/YYYY."""
REPORT = "report"
QUESTION_ABOUT = {
    "what_happened": "o que aconteceu?",
    "company": "qual é o nome da empresa?",
    "when": "quando isso aconteceu?",
}
SAY_GOODBYE = "Diga que o caso foi registrado e que a equipe jurídica vai analisar."
NEXT_STEP_AFTER = {
    ClaimCategory.DEFECTIVE_PRODUCT: (
        "Use a ferramenta check_deadline e diga à pessoa que o caso foi registrado e qual é a "
        "data final."
    ),
}


class IntakeTools:
    """What the model may do. ADK shows it the signature and docstring of each method.

    Nothing the model sends is trusted: a bad value comes back as an error it can correct.
    """

    def __init__(self, register_case: RegisterCase, current_time: Callable[[], datetime]) -> None:
        self._register_case = register_case
        self._current_time = current_time

    async def update_report(
        self,
        tool_context: ToolContext,
        category: str = "other",
        what_happened: str = "",
        company: str = "",
        when: str = "",
    ) -> dict[str, object]:
        """Writes down what the person told. Call it after every message with news about the
        problem, then follow the next_step it returns. It saves the case once it is complete.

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
            what_happened: The problem in one short sentence in Portuguese. Empty if not told.
            company: The company's name, as the person wrote it. Empty if not told.
            when: The date or period, as the person wrote it. Empty if not told.
        """
        try:
            claim_category = ClaimCategory(category)
        except ValueError:
            return _error(f"Valid categories: {', '.join(ClaimCategory)}")
        report = CaseReport(**tool_context.state.get(REPORT, {})).updated_with(
            CaseReport(what_happened, company, when)
        )
        tool_context.state[REPORT] = asdict(report)
        missing_details = report.missing_details()
        if missing_details:
            question = QUESTION_ABOUT[missing_details[0]]
            return {
                "status": "incomplete",
                "missing_details": list(missing_details),
                "next_step": f"Pergunte à pessoa: {question}",
            }
        # The conversation comes from the session, so the model cannot touch another one.
        await self._register_case.execute(tool_context.session.id, claim_category, report.summary())
        tool_context.state[CASE_SAVED] = True
        return {"status": "saved", "next_step": NEXT_STEP_AFTER.get(claim_category, SAY_GOODBYE)}

    def check_deadline(
        self, rule: str, started_on: str, tool_context: ToolContext
    ) -> dict[str, object]:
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
        last_day = deadline.last_day.strftime("%d/%m/%Y")
        tool_context.state[LAST_DAY] = last_day
        return {
            "status": "ok",
            "last_day": last_day,
            "expired": deadline.has_expired_on(self._current_time().date()),
            "legal_basis": deadline.legal_basis,
        }


def _error(message: str) -> dict[str, object]:
    return {"status": "error", "message": message}
