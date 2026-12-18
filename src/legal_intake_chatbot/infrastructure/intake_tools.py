from collections.abc import Callable
from dataclasses import asdict
from datetime import datetime

from google.adk.tools.tool_context import ToolContext

from legal_intake_chatbot.application.register_case import RegisterCase
from legal_intake_chatbot.domain.case_report import CaseReport
from legal_intake_chatbot.domain.claim_deadline import ClaimDeadline, DeadlineRule
from legal_intake_chatbot.domain.intake_case import ClaimCategory

SAVED_CATEGORY = "saved_category"
"""In the session state: the category of the case this conversation already saved."""

LAST_DAY = "last_day"
"""In the session state: the deadline check_deadline computed, as DD/MM/YYYY."""
DEADLINE_NOTE = "deadline_note"
"""In the session state: what the person is told about that deadline."""
REPORT = "report"
QUESTION_ABOUT = {
    "what_happened": "o que aconteceu?",
    "company": "qual é o nome da empresa?",
    "when": "quando isso aconteceu?",
}
SAY_GOODBYE = (
    "Diga só que o caso foi registrado e que um advogado parceiro vai analisar. Não fale de "
    "documentos nem de prazos: o sistema acrescenta os dois no fim da sua resposta."
)
CATEGORIES_WITH_A_DEADLINE = {ClaimCategory.DEFECTIVE_PRODUCT, ClaimCategory.UNPAID_SEVERANCE}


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
                bank_abuse: tarifa na conta-salário, débito não autorizado, juros abusivos ou
                    venda casada de um banco;
                abusive_collection: cobrança com humilhação, ameaça ou ligações sem parar;
                defective_product: produto com defeito;
                undelivered_order: compra que não chegou;
                flight_problem: voo cancelado ou atrasado, mala perdida;
                unpaid_severance: demitido sem receber a rescisão ou o FGTS;
                unpaid_wages: salário, hora extra, férias ou adicional não pagos;
                unregistered_work: trabalho sem carteira assinada ou PJ de fachada;
                unsafe_work: acidente de trabalho ou insalubridade;
                workplace_harassment: assédio ou humilhação no trabalho;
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
        tool_context.state[SAVED_CATEGORY] = claim_category.value
        return {
            "status": "saved",
            "next_step": SAY_GOODBYE,
            "needs_deadline": claim_category in CATEGORIES_WITH_A_DEADLINE
            and report.exact_date() is not None,
        }

    def check_deadline(self, rule: str, tool_context: ToolContext) -> dict[str, object]:
        """Computes the last day to complain about a defective product, to return an online
        purchase or to sue an employer after leaving the job. Useless for any other problem.
        Never compute the date yourself.

        Args:
            rule: One of online_purchase_return (changed their mind about an online purchase),
                non_durable_product_defect (food, cosmetics), durable_product_defect
                (phone, appliance, furniture), labor_lawsuit (the person left the job).
        """
        started_on = CaseReport(**tool_context.state.get(REPORT, {})).exact_date()
        if started_on is None:
            return _error("The report has no exact date, so there is no deadline to tell.")
        try:
            deadline = ClaimDeadline(DeadlineRule(rule), started_on)
        except ValueError as error:
            return _error(f"{error}. Valid rules: {', '.join(DeadlineRule)}")
        last_day = deadline.last_day.strftime("%d/%m/%Y")
        expired = deadline.has_expired_on(self._current_time().date())
        tool_context.state[LAST_DAY] = last_day
        tool_context.state[DEADLINE_NOTE] = (
            f"Prazo: {'terminou em' if expired else 'você tem até'} {last_day}, contando de "
            f"{deadline.started_on:%d/%m/%Y} ({deadline.legal_basis}). O advogado confirma."
        )
        return {
            "status": "ok",
            "last_day": last_day,
            "expired": expired,
            "legal_basis": deadline.legal_basis,
            "next_step": SAY_GOODBYE,
        }


def _error(message: str) -> dict[str, object]:
    return {"status": "error", "message": message}
