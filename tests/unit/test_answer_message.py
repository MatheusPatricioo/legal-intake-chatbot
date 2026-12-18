import pytest

from legal_intake_chatbot.application.answer_message import AnswerMessage
from legal_intake_chatbot.application.ports import AgentUnavailableError
from tests.fakes import InMemoryMessageLog, RecordingIntakeAgent, UnavailableIntakeAgent

pytestmark = pytest.mark.anyio


@pytest.fixture
def intake_agent() -> RecordingIntakeAgent:
    return RecordingIntakeAgent()


@pytest.fixture
def message_log() -> InMemoryMessageLog:
    return InMemoryMessageLog()


@pytest.fixture
def answer_message(
    intake_agent: RecordingIntakeAgent, message_log: InMemoryMessageLog
) -> AnswerMessage:
    return AnswerMessage(intake_agent, message_log)


async def test_agent_answers_the_message(
    answer_message: AnswerMessage, intake_agent: RecordingIntakeAgent
) -> None:
    reply = await answer_message.execute("message-1", "chat-1", "Fui cobrado em dobro")

    assert reply == "O que aconteceu?"
    assert intake_agent.received_messages == [("chat-1", "Fui cobrado em dobro")]


async def test_personal_data_never_reaches_the_model(
    answer_message: AnswerMessage, intake_agent: RecordingIntakeAgent
) -> None:
    await answer_message.execute("message-1", "chat-1", "Meu CPF é 123.456.789-09")

    assert intake_agent.received_messages == [("chat-1", "Meu CPF é [CPF]")]


async def test_message_delivered_twice_is_answered_once(
    answer_message: AnswerMessage, intake_agent: RecordingIntakeAgent
) -> None:
    first_reply = await answer_message.execute("message-1", "chat-1", "Oi")

    second_reply = await answer_message.execute("message-1", "chat-1", "Oi")

    assert second_reply == first_reply
    assert len(intake_agent.received_messages) == 1


async def test_failed_message_can_be_delivered_again(message_log: InMemoryMessageLog) -> None:
    with pytest.raises(AgentUnavailableError):
        await AnswerMessage(UnavailableIntakeAgent(), message_log).execute("m-1", "chat-1", "Oi")

    assert message_log.replies == {}
