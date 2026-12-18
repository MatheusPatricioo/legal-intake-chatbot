"""Puts the pieces together. The only place that knows every concrete class."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from fastapi import FastAPI
from google.adk.sessions import DatabaseSessionService
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from legal_intake_chatbot.application.answer_message import AnswerMessage
from legal_intake_chatbot.application.register_case import RegisterCase
from legal_intake_chatbot.infrastructure.adk_intake_agent import AdkIntakeAgent, choose_model
from legal_intake_chatbot.infrastructure.intake_tools import IntakeTools
from legal_intake_chatbot.infrastructure.masked_logging import configure_logging
from legal_intake_chatbot.infrastructure.settings import Settings
from legal_intake_chatbot.infrastructure.sql_database import create_tables
from legal_intake_chatbot.infrastructure.sql_repositories import (
    SqlCaseRepository,
    SqlMessageLog,
)
from legal_intake_chatbot.infrastructure.webhook_api import build_webhook_api

# Legal deadlines follow the consumer's calendar, whatever the server's time zone.
BRASILIA_TIME_ZONE = ZoneInfo("America/Sao_Paulo")


def current_time_in_brasilia() -> datetime:
    return datetime.now(BRASILIA_TIME_ZONE)


def build_intake_agent(model_name: str, engine: AsyncEngine) -> AdkIntakeAgent:
    register_case = RegisterCase(SqlCaseRepository(engine), current_time_in_brasilia)
    return AdkIntakeAgent(
        choose_model(model_name),
        IntakeTools(register_case, current_time_in_brasilia),
        DatabaseSessionService(db_engine=engine),
        current_time_in_brasilia,
    )


def create_app() -> FastAPI:
    load_dotenv()
    configure_logging()
    settings = Settings()
    engine = create_async_engine(settings.database_url)

    @asynccontextmanager
    async def database_lifespan(_: FastAPI) -> AsyncIterator[None]:
        await create_tables(engine)
        yield
        await engine.dispose()

    answer_message = AnswerMessage(
        build_intake_agent(settings.model_name, engine), SqlMessageLog(engine)
    )
    return build_webhook_api(
        answer_message, settings.webhook_token.get_secret_value(), database_lifespan
    )
