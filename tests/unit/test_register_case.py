import pytest

from legal_intake_chatbot.application.register_case import RegisterCase
from legal_intake_chatbot.domain.intake_case import ClaimCategory, IntakeCase
from tests.conftest import CURRENT_TIME
from tests.fakes import InMemoryCaseRepository

pytestmark = pytest.mark.anyio


@pytest.fixture
def case_repository() -> InMemoryCaseRepository:
    return InMemoryCaseRepository()


@pytest.fixture
def register_case(case_repository: InMemoryCaseRepository) -> RegisterCase:
    return RegisterCase(case_repository, current_time=lambda: CURRENT_TIME)


async def test_case_is_saved_for_the_legal_team(
    register_case: RegisterCase, case_repository: InMemoryCaseRepository
) -> None:
    await register_case.execute("chat-1", ClaimCategory.IMPROPER_CHARGE, "Cobrança em dobro.")

    assert case_repository.cases["chat-1"] == IntakeCase(
        conversation_id="chat-1",
        category=ClaimCategory.IMPROPER_CHARGE,
        summary="Cobrança em dobro.",
        registered_at=CURRENT_TIME,
    )


async def test_personal_data_never_reaches_the_summary(
    register_case: RegisterCase, case_repository: InMemoryCaseRepository
) -> None:
    await register_case.execute("chat-1", ClaimCategory.OTHER, "Cliente de CPF 123.456.789-09.")

    assert case_repository.cases["chat-1"].summary == "Cliente de CPF [CPF]."


async def test_case_without_a_summary_is_refused(register_case: RegisterCase) -> None:
    with pytest.raises(ValueError, match="summary"):
        await register_case.execute("chat-1", ClaimCategory.OTHER, "  ")
