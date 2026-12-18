from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from legal_intake_chatbot.domain.intake_case import ClaimArea, ClaimCategory, IntakeCase
from legal_intake_chatbot.infrastructure.sql_database import create_tables
from legal_intake_chatbot.infrastructure.sql_repositories import (
    SqlCaseRepository,
    SqlMessageLog,
)
from tests.conftest import CURRENT_TIME

pytestmark = pytest.mark.anyio


@pytest.fixture
async def engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path.as_posix()}/intake.sqlite3")
    await create_tables(engine)
    yield engine
    await engine.dispose()


def case_about(summary: str) -> IntakeCase:
    return IntakeCase("chat-1", ClaimCategory.IMPROPER_CHARGE, summary, CURRENT_TIME)


async def test_saved_case_is_found_by_its_conversation(engine: AsyncEngine) -> None:
    case_repository = SqlCaseRepository(engine)

    await case_repository.save(case_about("Cobrança em dobro."))

    assert await case_repository.find("chat-1") == case_about("Cobrança em dobro.")


async def test_conversation_without_a_case_finds_none(engine: AsyncEngine) -> None:
    assert await SqlCaseRepository(engine).find("chat-1") is None


async def test_saving_again_corrects_the_case(engine: AsyncEngine) -> None:
    case_repository = SqlCaseRepository(engine)
    await case_repository.save(case_about("Cobrança em dobro."))

    await case_repository.save(case_about("Cobrança em dobro de R$ 90."))

    assert await case_repository.find("chat-1") == case_about("Cobrança em dobro de R$ 90.")


async def test_time_of_another_time_zone_is_kept(engine: AsyncEngine) -> None:
    brasilia_time = CURRENT_TIME.astimezone(timezone(timedelta(hours=-3)))
    case_repository = SqlCaseRepository(engine)

    await case_repository.save(replace(case_about("Cobrança."), registered_at=brasilia_time))

    assert await case_repository.find("chat-1") == case_about("Cobrança.")


async def test_recorded_reply_is_found_by_its_message(engine: AsyncEngine) -> None:
    message_log = SqlMessageLog(engine)

    await message_log.record_reply("message-1", "O que aconteceu?")

    assert await message_log.find_reply("message-1") == "O que aconteceu?"


async def test_new_message_has_no_reply_yet(engine: AsyncEngine) -> None:
    assert await SqlMessageLog(engine).find_reply("message-1") is None


async def test_cases_of_an_area_come_newest_first(engine: AsyncEngine) -> None:
    case_repository = SqlCaseRepository(engine)
    older_case = case_about("Cobrança em dobro.")
    newer_case = replace(
        older_case, conversation_id="chat-2", registered_at=CURRENT_TIME + timedelta(hours=1)
    )
    labor_case = replace(
        older_case, conversation_id="chat-3", category=ClaimCategory.UNPAID_SEVERANCE
    )
    for intake_case in (older_case, newer_case, labor_case):
        await case_repository.save(intake_case)

    assert await case_repository.find_by_area(ClaimArea.CONSUMER) == [newer_case, older_case]
