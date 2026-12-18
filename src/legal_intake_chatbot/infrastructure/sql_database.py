from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Table(DeclarativeBase):
    pass


class IntakeCaseRow(Table):
    __tablename__ = "intake_cases"

    conversation_id: Mapped[str] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(index=True)
    summary: Mapped[str]
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AnsweredMessageRow(Table):
    __tablename__ = "answered_messages"

    message_id: Mapped[str] = mapped_column(primary_key=True)
    reply: Mapped[str]


async def create_tables(engine: AsyncEngine) -> None:
    # shortcut: only creates missing tables; use Alembic once a column has to change
    async with engine.begin() as connection:
        await connection.run_sync(Table.metadata.create_all)
