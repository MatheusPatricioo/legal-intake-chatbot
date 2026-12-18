from google.adk.models.lite_llm import LiteLlm

from legal_intake_chatbot.infrastructure.adk_intake_agent import choose_model


def test_gemini_is_used_directly_by_adk() -> None:
    assert choose_model("gemini-flash-latest") == "gemini-flash-latest"


def test_any_other_model_goes_through_litellm() -> None:
    assert isinstance(choose_model("ollama_chat/qwen2.5:7b"), LiteLlm)
