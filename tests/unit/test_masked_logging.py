import logging
import sys

from legal_intake_chatbot.infrastructure.masked_logging import MaskedFormatter


def test_personal_data_in_a_log_message_is_masked() -> None:
    record = logging.LogRecord("app", logging.INFO, "", 0, "CPF %s", ("123.456.789-09",), None)

    assert MaskedFormatter("%(message)s").format(record) == "CPF [CPF]"


def test_personal_data_in_a_traceback_is_masked() -> None:
    try:
        raise ValueError("cliente ana@example.com")
    except ValueError:
        record = logging.LogRecord("app", logging.ERROR, "", 0, "falhou", (), sys.exc_info())

    formatted_record = MaskedFormatter("%(message)s").format(record)

    assert "ana@example.com" not in formatted_record
    assert "cliente [EMAIL]" in formatted_record
