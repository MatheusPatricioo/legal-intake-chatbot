from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from pydantic import Field


class ScriptedModel(BaseLlm):
    """Stands in for the language model: gives the scripted answers, one per call."""

    model: str = "scripted"
    script: list[types.Part]
    requests: list[LlmRequest] = Field(default_factory=list)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        self.requests.append(llm_request.model_copy(deep=True))
        yield LlmResponse(content=types.Content(role="model", parts=[self.script.pop(0)]))


def says(text: str) -> types.Part:
    return types.Part(text=text)


def calls(tool_name: str, **arguments: str) -> types.Part:
    return types.Part(function_call=types.FunctionCall(name=tool_name, args=arguments))


def last_tool_result(model: ScriptedModel) -> dict[str, object]:
    """What the model read back from the tool it called last."""
    tool_response = (model.requests[-1].contents[-1].parts or [])[0].function_response
    assert tool_response is not None
    return tool_response.response or {}
