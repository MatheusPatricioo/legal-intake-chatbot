"""Catches a reply that states as done or computed something the code did not do."""

import re
from collections.abc import Mapping

from legal_intake_chatbot.infrastructure.intake_tools import LAST_DAY, SAVED_CATEGORY

CLAIM_OF_A_SAVED_CASE = re.compile(
    r"\b(registr(ei|amos|ad[ao])|salv(ei|amos|[ao])|(vou|vamos) registrar"
    r"|encaminh(ei|amos|ad[ao])|(vai|vão|irá|irão) analisar|analisar(á|ão))\b",
    re.IGNORECASE,
)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n")
ABOUT_A_DEADLINE = re.compile(r"\b(prazos?|até|data final|data limite|prescreve)\b", re.IGNORECASE)
DATE_OR_DURATION = re.compile(
    r"\b\d{1,2}/\d{1,2}(?:/\d{4})?|\b(?:\d+|um|dois|duas|três|cinco|trinta|noventa)"
    r"(?:\s+\([^)]*\))?\s+(?:dias?|m[eê]s(?:es)?|anos?)\b|\bexpir\w*",
    re.IGNORECASE,
)
TOOL_DATA = re.compile(r'\{\s*"|update_report|check_deadline', re.IGNORECASE)
TOOL_DATA_REMINDER = (
    "[Aviso do sistema] A pessoa não pode ver nomes nem dados das ferramentas. Responda de novo, "
    "só com a mensagem para ela."
)
SAVE_REMINDER = (
    "[Aviso do sistema] O caso ainda não foi salvo. Use agora a ferramenta update_report com o que "
    "a pessoa já contou e siga o next_step."
)
DEADLINE_REMINDER = (
    "[Aviso do sistema] Não fale de prazos nem de datas finais. Responda de novo sem isso."
)


def reminder_for(reply: str, session_state: Mapping[str, object]) -> str | None:
    """What to tell the model when its reply is not true, None when it can be sent."""
    if TOOL_DATA.search(reply):
        return TOOL_DATA_REMINDER
    if CLAIM_OF_A_SAVED_CASE.search(reply) and not session_state.get(SAVED_CATEGORY):
        return SAVE_REMINDER
    if _states_another_deadline(reply, session_state.get(LAST_DAY)):
        return DEADLINE_REMINDER
    return None


def _states_another_deadline(reply: str, last_day: object) -> bool:
    return any(
        ABOUT_A_DEADLINE.search(sentence)
        and any(stated != last_day for stated in DATE_OR_DURATION.findall(sentence))
        for sentence in SENTENCE_END.split(reply)
    )
