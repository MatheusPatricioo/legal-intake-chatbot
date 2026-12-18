"""Runs the real ADK agent, tools and session, with a scripted model."""

import pytest
from google.adk.sessions import InMemorySessionService

from legal_intake_chatbot.application.ports import AgentUnavailableError
from legal_intake_chatbot.application.register_case import RegisterCase
from legal_intake_chatbot.domain.intake_case import ClaimCategory
from legal_intake_chatbot.infrastructure.adk_intake_agent import AdkIntakeAgent
from legal_intake_chatbot.infrastructure.intake_tools import IntakeTools
from tests.conftest import CURRENT_TIME
from tests.fakes import InMemoryCaseRepository
from tests.scripted_model import ScriptedModel, calls, last_tool_result, says

pytestmark = pytest.mark.anyio


@pytest.fixture
def case_repository() -> InMemoryCaseRepository:
    return InMemoryCaseRepository()


def agent_with(model: ScriptedModel, case_repository: InMemoryCaseRepository) -> AdkIntakeAgent:
    register_case = RegisterCase(case_repository, current_time=lambda: CURRENT_TIME)
    tools = IntakeTools(register_case, current_time=lambda: CURRENT_TIME)
    return AdkIntakeAgent(model, tools, InMemorySessionService(), lambda: CURRENT_TIME)


async def test_agent_answers_with_the_words_of_the_model(
    case_repository: InMemoryCaseRepository,
) -> None:
    agent = agent_with(ScriptedModel(script=[says("O que aconteceu?")]), case_repository)

    assert await agent.reply_to("chat-1", "Oi") == "O que aconteceu?"


async def test_agent_remembers_the_conversation(case_repository: InMemoryCaseRepository) -> None:
    model = ScriptedModel(script=[says("Com qual empresa?"), says("Entendi.")])
    agent = agent_with(model, case_repository)
    await agent.reply_to("chat-1", "Fui cobrado em dobro")

    await agent.reply_to("chat-1", "Foi o banco")

    assert len(model.requests[-1].contents) == 3


async def test_agent_never_mixes_two_conversations(
    case_repository: InMemoryCaseRepository,
) -> None:
    model = ScriptedModel(script=[says("Com qual empresa?"), says("O que aconteceu?")])
    agent = agent_with(model, case_repository)
    await agent.reply_to("chat-1", "Fui cobrado em dobro")

    await agent.reply_to("chat-2", "Oi")

    assert len(model.requests[-1].contents) == 1


async def test_model_saves_the_case_of_its_own_conversation(
    case_repository: InMemoryCaseRepository,
) -> None:
    save_case = calls("save_case", category="improper_charge", summary="Banco cobrou em dobro.")
    agent = agent_with(ScriptedModel(script=[save_case, says("Registrado!")]), case_repository)

    reply = await agent.reply_to("chat-1", "O banco me cobrou em dobro")

    assert reply == "Registrado!"
    assert case_repository.cases["chat-1"].category is ClaimCategory.IMPROPER_CHARGE


async def test_category_the_model_invents_is_refused_with_the_valid_ones(
    case_repository: InMemoryCaseRepository,
) -> None:
    save_case = calls("save_case", category="banana", summary="Banco cobrou em dobro.")
    model = ScriptedModel(script=[save_case, says("Um momento.")])

    await agent_with(model, case_repository).reply_to("chat-1", "O banco me cobrou em dobro")

    assert case_repository.cases == {}
    assert last_tool_result(model)["status"] == "error"
    assert "improper_charge" in str(last_tool_result(model)["message"])


async def test_model_reads_the_deadline_computed_by_the_code(
    case_repository: InMemoryCaseRepository,
) -> None:
    check_deadline = calls("check_deadline", rule="online_purchase_return", started_on="2026-12-15")
    model = ScriptedModel(script=[check_deadline, says("Você tem até 22/12.")])

    await agent_with(model, case_repository).reply_to("chat-1", "Me arrependi da compra")

    assert last_tool_result(model) == {
        "status": "ok",
        "last_day": "22/12/2026",
        "expired": False,
        "legal_basis": "CDC, art. 49",
    }


async def test_date_the_model_writes_wrong_is_refused(
    case_repository: InMemoryCaseRepository,
) -> None:
    check_deadline = calls("check_deadline", rule="online_purchase_return", started_on="ontem")
    model = ScriptedModel(script=[check_deadline, says("Qual foi a data?")])

    await agent_with(model, case_repository).reply_to("chat-1", "Me arrependi da compra")

    assert last_tool_result(model)["status"] == "error"


async def test_model_that_never_stops_calling_tools_is_interrupted(
    case_repository: InMemoryCaseRepository,
) -> None:
    endless_calls = [calls("save_case", category="other", summary="Caso.") for _ in range(50)]
    agent = agent_with(ScriptedModel(script=endless_calls), case_repository)

    with pytest.raises(AgentUnavailableError):
        await agent.reply_to("chat-1", "Oi")


async def test_empty_answer_is_not_sent_to_the_consumer(
    case_repository: InMemoryCaseRepository,
) -> None:
    agent = agent_with(ScriptedModel(script=[says("")]), case_repository)

    with pytest.raises(AgentUnavailableError):
        await agent.reply_to("chat-1", "Oi")


@pytest.mark.parametrize(
    "tool_call_as_text",
    [
        'save_case {"category": "labor", "summary": "Rescisão não paga."}',
        'Vou registrar.\nSave_case({"category": "labor", "summary": "Rescisão não paga."})',
        '{"name": "save_case", "arguments": {"category": "labor", "summary": "Rescisão."}}',
    ],
)
async def test_tool_call_written_as_text_is_executed(
    case_repository: InMemoryCaseRepository, tool_call_as_text: str
) -> None:
    model = ScriptedModel(script=[says(tool_call_as_text), says("Registrado!")])

    reply = await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")

    assert reply == "Registrado!"
    assert case_repository.cases["chat-1"].category is ClaimCategory.LABOR


async def test_tool_call_cut_in_the_middle_is_not_sent_to_the_consumer(
    case_repository: InMemoryCaseRepository,
) -> None:
    model = ScriptedModel(script=[says('save_case {"category": "labor", "summ')])

    with pytest.raises(AgentUnavailableError):
        await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")


async def test_model_that_claims_a_case_it_never_saved_is_told_to_save_it(
    case_repository: InMemoryCaseRepository,
) -> None:
    save_case = calls("save_case", category="labor", summary="Rescisão não paga.")
    model = ScriptedModel(script=[says("Registrei o seu caso!"), save_case, says("Registrado.")])

    reply = await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")

    assert reply == "Registrado."
    assert "chat-1" in case_repository.cases


@pytest.mark.parametrize(
    "false_claim",
    ["Já está registrado.", "Salvamos seu caso.", "Os advogados analisarão o que aconteceu."],
)
async def test_false_claim_of_a_saved_case_never_reaches_the_consumer(
    case_repository: InMemoryCaseRepository, false_claim: str
) -> None:
    model = ScriptedModel(script=[says("Registrei o seu caso!"), says(false_claim)])

    with pytest.raises(AgentUnavailableError):
        await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")


async def test_case_saved_in_an_earlier_message_can_be_mentioned(
    case_repository: InMemoryCaseRepository,
) -> None:
    save_case = calls("save_case", category="labor", summary="Rescisão não paga.")
    model = ScriptedModel(script=[save_case, says("Registrado."), says("Seu caso foi salvo.")])
    agent = agent_with(model, case_repository)
    await agent.reply_to("chat-1", "Não pagaram a rescisão")

    assert await agent.reply_to("chat-1", "Salvou mesmo?") == "Seu caso foi salvo."


async def test_defective_product_leads_the_model_to_the_deadline(
    case_repository: InMemoryCaseRepository,
) -> None:
    save_case = calls("save_case", category="defective_product", summary="Geladeira parou.")
    model = ScriptedModel(script=[save_case, says("Registrado.")])

    await agent_with(model, case_repository).reply_to("chat-1", "A geladeira parou")

    assert "check_deadline" in str(last_tool_result(model)["next_step"])
