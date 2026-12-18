from collections.abc import Callable
from datetime import datetime

from legal_intake_chatbot.application.ports import CaseRepository
from legal_intake_chatbot.domain.intake_case import ClaimCategory, IntakeCase
from legal_intake_chatbot.domain.personal_data import mask_personal_data


class RegisterCase:
    def __init__(
        self, case_repository: CaseRepository, current_time: Callable[[], datetime]
    ) -> None:
        self._case_repository = case_repository
        self._current_time = current_time

    async def execute(self, conversation_id: str, category: ClaimCategory, summary: str) -> None:
        """Raises ValueError when there is no summary."""
        intake_case = IntakeCase(
            conversation_id=conversation_id,
            category=category,
            summary=mask_personal_data(summary),
            registered_at=self._current_time(),
        )
        await self._case_repository.save(intake_case)
