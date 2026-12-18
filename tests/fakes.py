from legal_intake_chatbot.application.ports import AgentUnavailableError
from legal_intake_chatbot.domain.intake_case import IntakeCase


class InMemoryCaseRepository:
    def __init__(self) -> None:
        self.cases: dict[str, IntakeCase] = {}

    async def save(self, intake_case: IntakeCase) -> None:
        self.cases[intake_case.conversation_id] = intake_case


class InMemoryMessageLog:
    def __init__(self) -> None:
        self.replies: dict[str, str] = {}

    async def find_reply(self, message_id: str) -> str | None:
        return self.replies.get(message_id)

    async def record_reply(self, message_id: str, reply: str) -> None:
        self.replies[message_id] = reply


class RecordingIntakeAgent:
    def __init__(self) -> None:
        self.received_messages: list[tuple[str, str]] = []

    async def reply_to(self, conversation_id: str, message: str) -> str:
        self.received_messages.append((conversation_id, message))
        return "O que aconteceu?"


class UnavailableIntakeAgent:
    async def reply_to(self, conversation_id: str, message: str) -> str:
        raise AgentUnavailableError("the model is off")
