import pytest

from legal_intake_chatbot.domain.personal_data import mask_personal_data


@pytest.mark.parametrize(
    ("text", "masked_text"),
    [
        ("Meu CPF é 123.456.789-09.", "Meu CPF é [CPF]."),
        ("CPF 12345678909", "CPF [CPF]"),
        ("Me liga no (31) 98765-4321", "Me liga no [PHONE]"),
        ("Zap +55 31 98765-4321", "Zap [PHONE]"),
        ("Fixo: 31 3456-7890", "Fixo: [PHONE]"),
        ("Escreve para ana.silva@example.com", "Escreve para [EMAIL]"),
    ],
)
def test_personal_data_is_masked(text: str, masked_text: str) -> None:
    assert mask_personal_data(text) == masked_text


@pytest.mark.parametrize(
    "text",
    ["Cobraram R$ 1.250,90 em 10/12/2026.", "Pedido 4821 de 2026-12-10", "Paguei 12 vezes"],
)
def test_details_the_triage_needs_are_kept(text: str) -> None:
    assert mask_personal_data(text) == text
