from legal_intake_chatbot.application.ports import IntakeAgent, MessageLog
from legal_intake_chatbot.domain.personal_data import mask_personal_data


class AnswerMessage:
    """Answers one chat message, once: chat platforms deliver a message again on a timeout."""

    def __init__(self, intake_agent: IntakeAgent, message_log: MessageLog) -> None:
        self._intake_agent = intake_agent
        self._message_log = message_log

    async def execute(self, message_id: str, conversation_id: str, message: str) -> str:
        """Raises AgentUnavailableError."""
        # shortcut: a copy that arrives while the first is being answered is answered too;
        # put a queue in front of the agent when the platform retries that fast
        earlier_reply = await self._message_log.find_reply(message_id)
        if earlier_reply is not None:
            return earlier_reply
        reply = await self._intake_agent.reply_to(conversation_id, mask_personal_data(message))
        await self._message_log.record_reply(message_id, reply)
        return reply
