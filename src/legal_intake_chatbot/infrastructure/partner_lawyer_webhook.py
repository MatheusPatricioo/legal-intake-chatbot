"""Takes a finished case to the system of the partner lawyers."""

import logging

import httpx

from legal_intake_chatbot.application.ports import HandoffError
from legal_intake_chatbot.domain.intake_case import IntakeCase
from legal_intake_chatbot.domain.required_documents import documents_for

logger = logging.getLogger(__name__)


class PartnerLawyerWebhook:
    def __init__(self, http_client: httpx.AsyncClient, url: str, token: str) -> None:
        self._http_client = http_client
        self._url = url
        self._token = token

    async def hand_off(self, intake_case: IntakeCase) -> None:
        payload = {
            "conversation_id": intake_case.conversation_id,
            "area": intake_case.category.area,
            "category": intake_case.category,
            "summary": intake_case.summary,
            "documents": documents_for(intake_case.category),
            "registered_at": intake_case.registered_at.isoformat(),
        }
        try:
            response = await self._http_client.post(
                self._url, json=payload, headers={"X-Webhook-Token": self._token}
            )
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise HandoffError(f"the partner webhook failed: {type(error).__name__}") from error


class LoggedHandoff:
    """Used while no partner webhook is configured: the case waits in GET /cases."""

    async def hand_off(self, intake_case: IntakeCase) -> None:
        logger.info(
            "Case %s is ready for a %s lawyer",
            intake_case.conversation_id,
            intake_case.category.area,
        )
