from datetime import UTC

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from legal_intake_chatbot.domain.intake_case import ClaimArea, ClaimCategory, IntakeCase
from legal_intake_chatbot.infrastructure.sql_database import AnsweredMessageRow, IntakeCaseRow

MAXIMUM_CASES_LISTED = 100


class SqlCaseRepository:
    def __init__(self, engine: AsyncEngine) -> None:
        self._open_session = async_sessionmaker(engine)

    async def save(self, intake_case: IntakeCase) -> None:
        async with self._open_session.begin() as session:
            await session.merge(
                IntakeCaseRow(
                    conversation_id=intake_case.conversation_id,
                    category=intake_case.category.value,
                    summary=intake_case.summary,
                    registered_at=intake_case.registered_at.astimezone(UTC),
                )
            )

    async def find(self, conversation_id: str) -> IntakeCase | None:
        async with self._open_session() as session:
            row = await session.get(IntakeCaseRow, conversation_id)
        return None if row is None else _case_in(row)

    async def find_by_area(self, area: ClaimArea) -> list[IntakeCase]:
        categories = [category.value for category in ClaimCategory if category.area is area]
        newest_cases = (
            select(IntakeCaseRow)
            .where(IntakeCaseRow.category.in_(categories))
            .order_by(IntakeCaseRow.registered_at.desc())
            .limit(MAXIMUM_CASES_LISTED)
        )
        async with self._open_session() as session:
            return [_case_in(row) for row in await session.scalars(newest_cases)]


def _case_in(row: IntakeCaseRow) -> IntakeCase:
    return IntakeCase(
        conversation_id=row.conversation_id,
        category=ClaimCategory(row.category),
        summary=row.summary,
        # Always saved in UTC, but SQLite gives it back without the time zone.
        registered_at=row.registered_at.replace(tzinfo=UTC),
    )


class SqlMessageLog:
    def __init__(self, engine: AsyncEngine) -> None:
        self._open_session = async_sessionmaker(engine)

    async def find_reply(self, message_id: str) -> str | None:
        async with self._open_session() as session:
            row = await session.get(AnsweredMessageRow, message_id)
        return None if row is None else row.reply

    async def record_reply(self, message_id: str, reply: str) -> None:
        async with self._open_session.begin() as session:
            await session.merge(AnsweredMessageRow(message_id=message_id, reply=reply))
