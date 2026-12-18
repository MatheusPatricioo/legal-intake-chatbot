"""Makes a small model use the tools. ADK runs these functions around each model call."""

import json
from collections.abc import Callable
from inspect import getdoc

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from pydantic import BaseModel

from legal_intake_chatbot.domain.claim_deadline import DeadlineRule
from legal_intake_chatbot.domain.intake_case import ClaimCategory
from legal_intake_chatbot.infrastructure.intake_tools import SAVED_CATEGORY, IntakeTools

TOOL_WITH_ARGUMENT = {
    "what_happened": IntakeTools.update_report.__name__,
    "rule": IntakeTools.check_deadline.__name__,
}


class ToldDetails(BaseModel):
    """The arguments of update_report."""

    category: ClaimCategory
    what_happened: str
    company: str
    when: str


class ChosenDeadline(BaseModel):
    """The arguments of check_deadline."""

    rule: DeadlineRule


def require_the_next_tool(callback_context: CallbackContext, llm_request: LlmRequest) -> None:
    """The report comes before any talk, and the deadline before the goodbye.

    Ollama ignores a request to force a tool call, but it does enforce a response schema. So the
    model must answer with the arguments as JSON, which make_written_tool_call turns into a call.
    """
    last_parts = (llm_request.contents[-1].parts if llm_request.contents else None) or []
    tool_results = [
        part.function_response.response or {} for part in last_parts if part.function_response
    ]
    if any(result.get("needs_deadline") for result in tool_results):
        _require(IntakeTools.check_deadline, ChosenDeadline, llm_request)
    elif not tool_results and not callback_context.state.get(SAVED_CATEGORY):
        _require(IntakeTools.update_report, ToldDetails, llm_request)


def _require(
    tool: Callable[..., object], arguments: type[BaseModel], llm_request: LlmRequest
) -> None:
    llm_request.config.tools = None
    llm_request.config.response_schema = arguments
    llm_request.config.response_mime_type = "application/json"
    llm_request.append_instructions(
        [
            f"Agora responda só com o JSON dos argumentos de {tool.__name__}. Um dado que a "
            f"pessoa ainda não contou fica com texto vazio.\n{getdoc(tool)}"
        ]
    )


def make_written_tool_call(
    callback_context: CallbackContext, llm_response: LlmResponse
) -> LlmResponse | None:
    """Turns arguments written as text into a tool call. None keeps the response as it is.

    The text around them is dropped: the model answers again once it reads the result.
    """
    parts = (llm_response.content.parts if llm_response.content else None) or []
    if any(part.function_call for part in parts):
        return None
    arguments = _first_json_object_in("".join(part.text or "" for part in parts))
    for argument, tool_name in TOOL_WITH_ARGUMENT.items():
        if argument in arguments:
            tool_call = types.Part.from_function_call(name=tool_name, args=arguments)
            return LlmResponse(content=types.Content(role="model", parts=[tool_call]))
    return None


def _first_json_object_in(text: str) -> dict[str, object]:
    start = text.find("{")
    if start == -1:
        return {}
    try:
        json_object, _ = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError:
        return {}
    # Either {"category": ...} or {"name": "update_report", "arguments": {"category": ...}}.
    arguments = json_object.get("arguments", json_object)
    return arguments if isinstance(arguments, dict) else {}
