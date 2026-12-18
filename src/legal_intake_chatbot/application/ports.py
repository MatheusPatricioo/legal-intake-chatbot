"""What the use cases need from the outside world; the infrastructure layer provides it."""

from typing import Protocol

from legal_intake_chatbot.domain.intake_case import ClaimArea, IntakeCase


class AgentUnavailableError(Exception):
    """The agent could not answer now; the same message may be tried again."""


class HandoffError(Exception):
    """The partner lawyers did not receive the case."""


class IntakeAgent(Protocol):
    async def reply_to(self, conversation_id: str, message: str) -> str:
        """Raises AgentUnavailableError."""
        ...


class CaseRepository(Protocol):
    async def save(self, intake_case: IntakeCase) -> None:
        """Replaces the case this conversation already had, if any."""
        ...

    async def find_by_area(self, area: ClaimArea) -> list[IntakeCase]:
        """The newest cases first."""
        ...


class PartnerLawyers(Protocol):
    async def hand_off(self, intake_case: IntakeCase) -> None:
        """Sends the case again when it changes, with the same conversation_id.

        Raises HandoffError.
        """
        ...


class MessageLog(Protocol):
    async def find_reply(self, message_id: str) -> str | None: ...

    async def record_reply(self, message_id: str, reply: str) -> None: ...
