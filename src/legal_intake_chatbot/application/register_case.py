import logging
from collections.abc import Callable
from datetime import datetime

from legal_intake_chatbot.application.ports import CaseRepository, HandoffError, PartnerLawyers
from legal_intake_chatbot.domain.intake_case import ClaimCategory, IntakeCase
from legal_intake_chatbot.domain.personal_data import mask_personal_data

logger = logging.getLogger(__name__)


class RegisterCase:
    def __init__(
        self,
        case_repository: CaseRepository,
        partner_lawyers: PartnerLawyers,
        current_time: Callable[[], datetime],
    ) -> None:
        self._case_repository = case_repository
        self._partner_lawyers = partner_lawyers
        self._current_time = current_time

    async def execute(self, conversation_id: str, category: ClaimCategory, summary: str) -> None:
        """Saves first, so a case survives even when the partner lawyer cannot be reached.

        Raises ValueError when there is no summary.
        """
        intake_case = IntakeCase(
            conversation_id=conversation_id,
            category=category,
            summary=mask_personal_data(summary),
            registered_at=self._current_time(),
        )
        await self._case_repository.save(intake_case)
        try:
            await self._partner_lawyers.hand_off(intake_case)
        except HandoffError:
            # shortcut: nothing retries it; add an outbox table once a real partner depends on it
            logger.exception("Case %s saved but not handed off", conversation_id)
