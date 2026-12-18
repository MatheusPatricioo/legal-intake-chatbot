"""Catches a reply that states as done or computed something the code did not do."""

import re
from collections.abc import Mapping

from legal_intake_chatbot.infrastructure.intake_tools import CASE_SAVED, LAST_DAY

CLAIM_OF_A_SAVED_CASE = re.compile(
    r"\b(registr(ei|amos|ad[ao])|salv(ei|amos|[ao])|vou registrar"
    r"|(vai|vão|irá|irão) analisar|analisar(á|ão))\b",
    re.IGNORECASE,
)
STATED_DEADLINE = re.compile(r"\baté\s+(?:o\s+)?(?:dia\s+)?(\d{2}/\d{2}/\d{4})", re.IGNORECASE)
SAVE_REMINDER = (
    "[Aviso do sistema] O caso ainda não foi salvo. Use agora a ferramenta update_report com o que "
    "a pessoa já contou e siga o next_step."
)
DEADLINE_REMINDER = (
    "[Aviso do sistema] Essa data final está errada. Use agora a ferramenta check_deadline e "
    "repita a resposta com a data que ela devolver."
)


def reminder_for(reply: str, session_state: Mapping[str, object]) -> str | None:
    """What to tell the model when its reply is not true, None when it can be sent."""
    if CLAIM_OF_A_SAVED_CASE.search(reply) and not session_state.get(CASE_SAVED):
        return SAVE_REMINDER
    stated_deadline = STATED_DEADLINE.search(reply)
    if stated_deadline and stated_deadline[1] != session_state.get(LAST_DAY):
        return DEADLINE_REMINDER
    return None
