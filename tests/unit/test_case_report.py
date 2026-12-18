from datetime import date

import pytest

from legal_intake_chatbot.domain.case_report import CaseReport


@pytest.fixture
def complete_report() -> CaseReport:
    return CaseReport(
        what_happened="Geladeira parou de gelar", company="Casa Fria", when="01/12/2026"
    )


def test_empty_report_misses_every_detail() -> None:
    assert CaseReport().missing_details() == ("what_happened", "company", "when")


def test_complete_report_misses_nothing(complete_report: CaseReport) -> None:
    assert complete_report.missing_details() == ()


def test_new_details_join_the_ones_already_known() -> None:
    report = CaseReport(what_happened="Geladeira parou de gelar")

    updated_report = report.updated_with(CaseReport(company="Casa Fria"))

    assert updated_report == CaseReport("Geladeira parou de gelar", "Casa Fria")


def test_blank_detail_never_erases_a_known_one(complete_report: CaseReport) -> None:
    assert complete_report.updated_with(CaseReport(company="  ")) == complete_report


def test_summary_tells_the_whole_case(complete_report: CaseReport) -> None:
    assert complete_report.summary() == (
        "Geladeira parou de gelar. Empresa: Casa Fria. Quando: 01/12/2026."
    )


@pytest.mark.parametrize("when", ["saí em 30/11/2026", "2026-11-30"])
def test_exact_date_is_read_from_the_words_of_the_person(when: str) -> None:
    assert CaseReport(when=when).exact_date() == date(2026, 11, 30)


@pytest.mark.parametrize("when", ["", "mês passado", "31/02/2026"])
def test_vague_or_impossible_date_is_not_guessed(when: str) -> None:
    assert CaseReport(when=when).exact_date() is None
