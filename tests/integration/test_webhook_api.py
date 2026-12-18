import pytest
from fastapi.testclient import TestClient

from legal_intake_chatbot.application.answer_message import AnswerMessage
from legal_intake_chatbot.domain.intake_case import ClaimCategory, IntakeCase
from legal_intake_chatbot.infrastructure.webhook_api import build_webhook_api
from tests.conftest import CURRENT_TIME
from tests.fakes import (
    InMemoryCaseRepository,
    InMemoryMessageLog,
    RecordingIntakeAgent,
    UnavailableIntakeAgent,
)

WEBHOOK_TOKEN = "test-token"
AUTHORIZED = {"X-Webhook-Token": WEBHOOK_TOKEN}
MESSAGE = {"message_id": "message-1", "conversation_id": "chat-1", "text": "Oi"}


@pytest.fixture
def case_repository() -> InMemoryCaseRepository:
    return InMemoryCaseRepository()


@pytest.fixture
def client(case_repository: InMemoryCaseRepository) -> TestClient:
    answer_message = AnswerMessage(RecordingIntakeAgent(), InMemoryMessageLog())
    return TestClient(build_webhook_api(answer_message, case_repository, WEBHOOK_TOKEN))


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
    client = TestClient(build_webhook_api(answer_message, InMemoryCaseRepository(), WEBHOOK_TOKEN))

    response = client.post("/webhooks/messages", json=MESSAGE, headers=AUTHORIZED)

    assert response.status_code == 503


def test_health_check_needs_no_token(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_cases_are_listed_for_the_lawyers_of_their_area(
    client: TestClient, case_repository: InMemoryCaseRepository
) -> None:
    case_repository.cases = {
        "chat-1": IntakeCase("chat-1", ClaimCategory.IMPROPER_CHARGE, "Cobrança.", CURRENT_TIME),
        "chat-2": IntakeCase("chat-2", ClaimCategory.UNPAID_SEVERANCE, "Rescisão.", CURRENT_TIME),
    }

    response = client.get("/cases", params={"area": "labor"}, headers=AUTHORIZED)

    assert [case["conversation_id"] for case in response.json()] == ["chat-2"]


def test_cases_are_never_listed_without_the_token(client: TestClient) -> None:
    assert client.get("/cases", params={"area": "labor"}).status_code == 401
