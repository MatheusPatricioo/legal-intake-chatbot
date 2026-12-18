import json

import httpx
import pytest

from legal_intake_chatbot.application.ports import HandoffError
from legal_intake_chatbot.domain.intake_case import ClaimCategory, IntakeCase
from legal_intake_chatbot.infrastructure.partner_lawyer_webhook import PartnerLawyerWebhook
from tests.conftest import CURRENT_TIME

pytestmark = pytest.mark.anyio

SEVERANCE_CASE = IntakeCase(
    "chat-1", ClaimCategory.UNPAID_SEVERANCE, "Rescisão não paga.", CURRENT_TIME
)


def webhook_answering(status_code: int, requests: list[httpx.Request]) -> PartnerLawyerWebhook:
    def answer(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(status_code)

    http_client = httpx.AsyncClient(transport=httpx.MockTransport(answer))
    return PartnerLawyerWebhook(http_client, "https://partner.example/cases", "partner-token")


async def test_case_is_sent_with_its_area_and_documents() -> None:
    requests: list[httpx.Request] = []

    await webhook_answering(202, requests).hand_off(SEVERANCE_CASE)

    sent_case = json.loads(requests[0].content)
    assert requests[0].headers["X-Webhook-Token"] == "partner-token"
    assert sent_case["area"] == "labor"
    assert sent_case["summary"] == "Rescisão não paga."
    assert "Carteira de trabalho" in sent_case["documents"][0]


async def test_refusal_of_the_partner_system_is_reported() -> None:
    with pytest.raises(HandoffError):
        await webhook_answering(500, []).hand_off(SEVERANCE_CASE)
