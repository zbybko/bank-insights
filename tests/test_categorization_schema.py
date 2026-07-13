"""Schema validation tests (CLAUDE.md minimum coverage: categorization schema)."""

import pytest
from pydantic import ValidationError

from bank_insights.core.categories import CATEGORY_DESCRIPTIONS, Category
from bank_insights.enrichment.schema import CategorizationResult


def test_valid_result() -> None:
    result = CategorizationResult(
        category=Category.GROCERIES, confidence=0.92, reasoning="Supermarket purchase"
    )
    assert result.category is Category.GROCERIES


@pytest.mark.parametrize("confidence", [-0.1, 1.1, 5.0])
def test_confidence_out_of_bounds_rejected(confidence: float) -> None:
    with pytest.raises(ValidationError):
        CategorizationResult(category=Category.OTHER, confidence=confidence, reasoning="x")


def test_unknown_category_rejected() -> None:
    with pytest.raises(ValidationError):
        CategorizationResult.model_validate(
            {"category": "crypto", "confidence": 0.5, "reasoning": "x"}
        )


def test_empty_reasoning_rejected() -> None:
    with pytest.raises(ValidationError):
        CategorizationResult(category=Category.OTHER, confidence=0.5, reasoning="")


def test_every_category_has_a_prompt_definition() -> None:
    # The prompt is built from CATEGORY_DESCRIPTIONS; a category missing there
    # would be invisible to the model yet valid in the schema.
    assert set(CATEGORY_DESCRIPTIONS) == set(Category)
