"""Small models sometimes write a tool call in the message instead of making it."""

import json
import re

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_response import LlmResponse
from google.genai import types

TOOL_NAME = re.compile(r"\b(update_report|check_deadline)\b", re.IGNORECASE)


def make_written_tool_call(
    callback_context: CallbackContext, llm_response: LlmResponse
) -> LlmResponse | None:
    """An ADK after-model callback: None keeps the response as it is.

    The text around the call is dropped: the model answers again once it reads the result.
    """
    parts = (llm_response.content.parts if llm_response.content else None) or []
    text = "".join(part.text or "" for part in parts)
    tool_name = TOOL_NAME.search(text)
    if tool_name is None or any(part.function_call for part in parts):
        return None
    arguments = _first_json_object_in(text)
    # A call that cannot be read becomes an empty answer, which is never sent to the consumer.
    recovered_parts = (
        [types.Part.from_function_call(name=tool_name[1].lower(), args=arguments)]
        if arguments
        else []
    )
    return LlmResponse(content=types.Content(role="model", parts=recovered_parts))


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
