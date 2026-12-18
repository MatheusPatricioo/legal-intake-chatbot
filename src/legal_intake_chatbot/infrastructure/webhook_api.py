import logging
from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field
from starlette.types import Lifespan

from legal_intake_chatbot.application.answer_message import AnswerMessage
from legal_intake_chatbot.application.ports import AgentUnavailableError, CaseRepository
from legal_intake_chatbot.domain.intake_case import ClaimArea, IntakeCase

logger = logging.getLogger(__name__)


class IncomingMessage(BaseModel):
    message_id: str = Field(min_length=1, max_length=200)
    conversation_id: str = Field(min_length=1, max_length=128)
    text: str = Field(min_length=1, max_length=4000)


class Reply(BaseModel):
    reply: str


def build_webhook_api(
    answer_message: AnswerMessage,
    case_repository: CaseRepository,
    webhook_token: str,
    lifespan: Lifespan[FastAPI] | None = None,
) -> FastAPI:
    api = FastAPI(title="Legal intake chatbot", lifespan=lifespan)

    def require_token(x_webhook_token: Annotated[str, Header()] = "") -> None:
        if not compare_digest(x_webhook_token.encode(), webhook_token.encode()):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "wrong or missing X-Webhook-Token")

    @api.post("/webhooks/messages", dependencies=[Depends(require_token)])
    async def receive_message(message: IncomingMessage) -> Reply:
        try:
            reply = await answer_message.execute(
                message.message_id, message.conversation_id, message.text
            )
        except AgentUnavailableError as error:
            logger.exception("Message not answered")
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE, "try again in a moment"
            ) from error
        return Reply(reply=reply)

    @api.get("/cases", dependencies=[Depends(require_token)])
    async def list_cases(area: ClaimArea) -> list[IntakeCase]:
        return await case_repository.find_by_area(area)

    @api.get("/health")
    def check_health() -> dict[str, str]:
        return {"status": "ok"}

    return api
