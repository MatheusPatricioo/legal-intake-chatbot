import pytest

from legal_intake_chatbot.domain.intake_case import ClaimArea, ClaimCategory
from legal_intake_chatbot.domain.required_documents import documents_for


@pytest.mark.parametrize(
    ("category", "area"),
    [
        (ClaimCategory.UNDUE_CREDIT_LISTING, ClaimArea.CONSUMER),
        (ClaimCategory.UNPAID_SEVERANCE, ClaimArea.LABOR),
        (ClaimCategory.OTHER, ClaimArea.UNCLEAR),
    ],
)
def test_category_decides_which_lawyer_gets_the_case(
    category: ClaimCategory, area: ClaimArea
) -> None:
    assert category.area is area


@pytest.mark.parametrize("category", ClaimCategory)
def test_every_category_has_documents_to_ask_for(category: ClaimCategory) -> None:
    assert documents_for(category)
