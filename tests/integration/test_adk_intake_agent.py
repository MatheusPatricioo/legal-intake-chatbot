"""Runs the real ADK agent, tools and session, with a scripted model."""

import json

import pytest
from google.adk.sessions import InMemorySessionService

from legal_intake_chatbot.application.ports import AgentUnavailableError
from legal_intake_chatbot.application.register_case import RegisterCase
from legal_intake_chatbot.domain.intake_case import ClaimCategory
from legal_intake_chatbot.infrastructure.adk_intake_agent import AdkIntakeAgent
from legal_intake_chatbot.infrastructure.intake_tools import IntakeTools
from legal_intake_chatbot.infrastructure.model_callbacks import ChosenDeadline, ToldDetails
from tests.conftest import CURRENT_TIME
from tests.fakes import InMemoryCaseRepository, RecordingPartnerLawyers
from tests.scripted_model import ScriptedModel, calls, last_tool_result, says

pytestmark = pytest.mark.anyio

COMPLETE_REPORT = {
    "category": "unpaid_severance",
    "what_happened": "Rescisão não paga",
    "company": "Transportes Zeta",
    "when": "30/11/2026",
}

OVERTIME_REPORT = {**COMPLETE_REPORT, "category": "unpaid_wages"}


@pytest.fixture
def case_repository() -> InMemoryCaseRepository:
    return InMemoryCaseRepository()


def agent_with(model: ScriptedModel, case_repository: InMemoryCaseRepository) -> AdkIntakeAgent:
    register_case = RegisterCase(
        case_repository, RecordingPartnerLawyers(), current_time=lambda: CURRENT_TIME
    )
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
    update_report = calls("update_report", **{**COMPLETE_REPORT, "category": "improper_charge"})
    agent = agent_with(ScriptedModel(script=[update_report, says("Registrado!")]), case_repository)

    reply = await agent.reply_to("chat-1", "O banco me cobrou em dobro")

    assert reply.startswith("Registrado!")
    assert case_repository.cases["chat-1"].category is ClaimCategory.IMPROPER_CHARGE


async def test_category_the_model_invents_is_refused_with_the_valid_ones(
    case_repository: InMemoryCaseRepository,
) -> None:
    update_report = calls("update_report", **{**COMPLETE_REPORT, "category": "banana"})
    model = ScriptedModel(script=[update_report, says("Um momento.")])

    await agent_with(model, case_repository).reply_to("chat-1", "O banco me cobrou em dobro")

    assert case_repository.cases == {}
    assert last_tool_result(model)["status"] == "error"
    assert "improper_charge" in str(last_tool_result(model)["message"])


async def test_deadline_told_to_the_person_is_the_one_the_code_computed(
    case_repository: InMemoryCaseRepository,
) -> None:
    check_deadline = calls("check_deadline", rule="labor_lawsuit")
    model = ScriptedModel(
        script=[calls("update_report", **COMPLETE_REPORT), check_deadline, says("Registrado.")]
    )

    reply = await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")

    assert "Prazo: você tem até 30/11/2028, contando de 30/11/2026" in reply


async def test_deadline_already_over_is_told_as_over(
    case_repository: InMemoryCaseRepository,
) -> None:
    update_report = calls(
        "update_report",
        **{**COMPLETE_REPORT, "category": "defective_product", "when": "01/08/2026"},
    )
    check_deadline = calls("check_deadline", rule="durable_product_defect")
    model = ScriptedModel(script=[update_report, check_deadline, says("Registrado.")])

    reply = await agent_with(model, case_repository).reply_to("chat-1", "A geladeira parou")

    assert "Prazo: terminou em 30/10/2026" in reply


async def test_deadline_rule_the_model_invents_is_refused(
    case_repository: InMemoryCaseRepository,
) -> None:
    update_report = calls("update_report", **COMPLETE_REPORT)
    check_deadline = calls("check_deadline", rule="banana")
    model = ScriptedModel(script=[update_report, check_deadline, says("Registrado.")])

    await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")

    assert last_tool_result(model)["status"] == "error"


async def test_model_that_never_stops_calling_tools_is_interrupted(
    case_repository: InMemoryCaseRepository,
) -> None:
    endless_calls = [calls("update_report", what_happened="Cobrança") for _ in range(50)]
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
        f"update_report {json.dumps(COMPLETE_REPORT)}",
        f"Vou anotar.\nUpdate_report({json.dumps(COMPLETE_REPORT)})",
        json.dumps({"name": "update_report", "arguments": COMPLETE_REPORT}),
        f"forgettable_report {json.dumps(COMPLETE_REPORT)}",
    ],
)
async def test_tool_call_written_as_text_is_executed(
    case_repository: InMemoryCaseRepository, tool_call_as_text: str
) -> None:
    model = ScriptedModel(script=[says(tool_call_as_text), says("Registrado!")])

    reply = await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")

    assert reply.startswith("Registrado!")
    assert case_repository.cases["chat-1"].category is ClaimCategory.UNPAID_SEVERANCE


async def test_tool_call_cut_in_the_middle_is_not_sent_to_the_consumer(
    case_repository: InMemoryCaseRepository,
) -> None:
    cut_call = 'update_report {"category": "unpaid_severance", "wh'
    model = ScriptedModel(script=[says(cut_call), says(cut_call)])

    with pytest.raises(AgentUnavailableError):
        await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")


async def test_model_that_claims_a_case_it_never_saved_is_told_to_save_it(
    case_repository: InMemoryCaseRepository,
) -> None:
    update_report = calls("update_report", **COMPLETE_REPORT)
    model = ScriptedModel(
        script=[says("Registrei o seu caso!"), update_report, says("Registrado.")]
    )

    reply = await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")

    assert reply.startswith("Registrado.")
    assert "chat-1" in case_repository.cases


@pytest.mark.parametrize(
    "false_claim",
    [
        "Já está registrado.",
        "Salvamos seu caso.",
        "Os advogados analisarão o que aconteceu.",
        "Seu caso foi encaminhado.",
    ],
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
    update_report = calls("update_report", **COMPLETE_REPORT)
    model = ScriptedModel(script=[update_report, says("Registrado."), says("Seu caso foi salvo.")])
    agent = agent_with(model, case_repository)
    await agent.reply_to("chat-1", "Não pagaram a rescisão")

    assert await agent.reply_to("chat-1", "Salvou mesmo?") == "Seu caso foi salvo."


@pytest.mark.parametrize(
    ("when", "required_answer"), [("30/11/2026", ChosenDeadline), ("mês passado", None)]
)
async def test_deadline_is_required_only_when_the_date_is_known(
    case_repository: InMemoryCaseRepository, when: str, required_answer: type | None
) -> None:
    update_report = calls("update_report", **{**COMPLETE_REPORT, "when": when})
    model = ScriptedModel(script=[update_report, says("Registrado.")])

    await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")

    assert model.requests[-1].config.response_schema is required_answer


async def test_incomplete_report_tells_the_model_what_to_ask(
    case_repository: InMemoryCaseRepository,
) -> None:
    update_report = calls(
        "update_report", category="unpaid_severance", what_happened="Rescisão não paga"
    )
    model = ScriptedModel(script=[update_report, says("Com qual empresa?")])

    await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")

    assert case_repository.cases == {}
    assert last_tool_result(model)["missing_details"] == ["company", "when"]


async def test_case_is_saved_once_the_last_detail_arrives(
    case_repository: InMemoryCaseRepository,
) -> None:
    first_update = calls(
        "update_report", category="unpaid_severance", what_happened="Rescisão não paga"
    )
    last_update = calls(
        "update_report", category="unpaid_severance", company="Transportes Zeta", when="30/11/2026"
    )
    model = ScriptedModel(
        script=[first_update, says("Qual empresa, e quando?"), last_update, says("Registrado.")]
    )
    agent = agent_with(model, case_repository)
    await agent.reply_to("chat-1", "Não pagaram a rescisão")

    await agent.reply_to("chat-1", "Transportes Zeta, em 30/11/2026")

    assert case_repository.cases["chat-1"].summary == (
        "Rescisão não paga. Empresa: Transportes Zeta. Quando: 30/11/2026."
    )


@pytest.mark.parametrize(
    "invented_deadline",
    [
        "Você tem até 15/12/2027.",
        "O prazo é de 30 dias.",
        "Você tem até 30 (trinta) dias para reclamar.",
        "A data final para falar com um advogado é 30/12/2026.",
        "O prazo é de dois anos.",
    ],
)
async def test_deadline_the_model_invents_never_reaches_the_consumer(
    case_repository: InMemoryCaseRepository, invented_deadline: str
) -> None:
    model = ScriptedModel(script=[says(invented_deadline), says("Com qual empresa?")])

    reply = await agent_with(model, case_repository).reply_to("chat-1", "Me arrependi da compra")

    assert reply == "Com qual empresa?"


async def test_date_that_is_not_a_deadline_can_be_repeated(
    case_repository: InMemoryCaseRepository,
) -> None:
    confirmation = "Você saiu em 30/11/2026, certo?"
    agent = agent_with(ScriptedModel(script=[says(confirmation)]), case_repository)

    assert await agent.reply_to("chat-1", "Saí em 30/11/2026") == confirmation


async def test_reply_that_closes_the_case_lists_the_documents_to_gather(
    case_repository: InMemoryCaseRepository,
) -> None:
    model = ScriptedModel(script=[calls("update_report", **COMPLETE_REPORT), says("Registrado.")])

    reply = await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")

    assert "- Termo de rescisão" in reply


async def test_documents_are_listed_only_once(case_repository: InMemoryCaseRepository) -> None:
    update_report = calls("update_report", **COMPLETE_REPORT)
    model = ScriptedModel(
        script=[update_report, says("Registrado."), update_report, says("Anotado.")]
    )
    agent = agent_with(model, case_repository)
    await agent.reply_to("chat-1", "Não pagaram a rescisão")

    assert await agent.reply_to("chat-1", "Foi sem justa causa") == "Anotado."


async def test_tool_data_in_a_reply_never_reaches_the_consumer(
    case_repository: InMemoryCaseRepository,
) -> None:
    leaked_call = 'relatorio {"company": "Lojas Lambda"}'
    model = ScriptedModel(script=[says(leaked_call), says("Com qual empresa?")])

    reply = await agent_with(model, case_repository).reply_to("chat-1", "Fui humilhado")

    assert reply == "Com qual empresa?"


async def test_first_answer_to_a_message_must_be_the_report(
    case_repository: InMemoryCaseRepository,
) -> None:
    model = ScriptedModel(script=[says(json.dumps(OVERTIME_REPORT)), says("Registrado.")])

    await agent_with(model, case_repository).reply_to("chat-1", "Não pagaram a rescisão")

    assert [request.config.response_schema for request in model.requests] == [ToldDetails, None]
    assert "chat-1" in case_repository.cases


async def test_conversation_is_free_once_the_case_is_saved(
    case_repository: InMemoryCaseRepository,
) -> None:
    update_report = calls("update_report", **COMPLETE_REPORT)
    model = ScriptedModel(script=[update_report, says("Registrado."), says("Por nada!")])
    agent = agent_with(model, case_repository)
    await agent.reply_to("chat-1", "Não pagaram a rescisão")

    await agent.reply_to("chat-1", "Obrigado")

    assert model.requests[-1].config.response_schema is None


async def test_saved_case_is_confirmed_even_when_the_model_cannot_say_it(
    case_repository: InMemoryCaseRepository,
) -> None:
    update_report = calls("update_report", **OVERTIME_REPORT)
    model = ScriptedModel(script=[update_report, says("O prazo é de 5 dias."), says("")])

    reply = await agent_with(model, case_repository).reply_to("chat-1", "Não pagam hora extra")

    assert reply.startswith("Seu caso foi registrado")
    assert "- Holerites" in reply
