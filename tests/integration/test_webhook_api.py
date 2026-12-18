import pytest
from fastapi.testclient import TestClient

from legal_intake_chatbot.application.answer_message import AnswerMessage
from legal_intake_chatbot.infrastructure.webhook_api import build_webhook_api
from tests.fakes import InMemoryMessageLog, RecordingIntakeAgent, UnavailableIntakeAgent

WEBHOOK_TOKEN = "test-token"
AUTHORIZED = {"X-Webhook-Token": WEBHOOK_TOKEN}
MESSAGE = {"message_id": "message-1", "conversation_id": "chat-1", "text": "Oi"}


@pytest.fixture
def client() -> TestClient:
    answer_message = AnswerMessage(RecordingIntakeAgent(), InMemoryMessageLog())
    return TestClient(build_webhook_api(answer_message, WEBHOOK_TOKEN))


def test_message_is_answered(client: TestClient) -> None:
    response = client.post("/webhooks/messages", json=MESSAGE, headers=AUTHORIZED)

    assert response.status_code == 200
    assert response.json() == {"reply": "O que aconteceu?"}


@pytest.mark.parametrize("headers", [{}, {"X-Webhook-Token": "wrong"}])
def test_caller_without_the_token_is_refused(client: TestClient, headers: dict[str, str]) -> None:
    response = client.post("/webhooks/messages", json=MESSAGE, headers=headers)

    assert response.status_code == 401


@pytest.mark.parametrize("text", ["", "a" * 4001])
def test_message_of_an_unacceptable_size_is_refused(client: TestClient, text: str) -> None:
    response = client.post("/webhooks/messages", json={**MESSAGE, "text": text}, headers=AUTHORIZED)

    assert response.status_code == 422


def test_unavailable_agent_asks_the_platform_to_try_again() -> None:
    answer_message = AnswerMessage(UnavailableIntakeAgent(), InMemoryMessageLog())
    client = TestClient(build_webhook_api(answer_message, WEBHOOK_TOKEN))

    response = client.post("/webhooks/messages", json=MESSAGE, headers=AUTHORIZED)

    assert response.status_code == 503


def test_health_check_needs_no_token(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
