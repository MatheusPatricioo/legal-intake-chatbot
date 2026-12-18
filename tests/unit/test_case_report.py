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
