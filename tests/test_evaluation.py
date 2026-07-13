from pathlib import Path

import pytest

from bank_insights.core.categories import Category
from bank_insights.enrichment.evaluation import (
    EvalExample,
    load_eval_set,
    render_markdown_table,
    score_predictions,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _example(label: Category) -> EvalExample:
    return EvalExample(
        counterparty="X", description="y", amount="-1.00", currency="EUR", label=label
    )


def test_accuracy_counts_flagged_as_wrong() -> None:
    examples = [_example(Category.GROCERIES)] * 4
    predictions: list[Category | None] = [
        Category.GROCERIES,  # correct
        Category.SHOPPING,  # wrong
        None,  # flagged — must not be excluded from the denominator
        Category.GROCERIES,  # correct
    ]
    score = score_predictions("m", examples, predictions)
    assert score.accuracy == 0.5
    assert score.flagged == 1
    assert score.confusions == (("groceries", "shopping", 1),)


def test_length_mismatch_raises() -> None:
    with pytest.raises(ValueError, match="predictions"):
        score_predictions("m", [_example(Category.OTHER)], [])


def test_markdown_table_sorted_by_accuracy() -> None:
    examples = [_example(Category.GROCERIES)] * 2
    weak = score_predictions("weak", examples, [None, Category.GROCERIES])
    strong = score_predictions("strong", examples, [Category.GROCERIES, Category.GROCERIES])
    table = render_markdown_table([weak, strong])
    assert table.index("strong") < table.index("weak")
    assert "100.0%" in table


def test_committed_eval_set_is_valid_and_large_enough() -> None:
    # load_eval_set enforces the 100+ rule from CLAUDE.md and validates every
    # line against the schema — so a broken committed file fails CI.
    examples = load_eval_set(PROJECT_ROOT / "eval" / "eval_set.jsonl")
    assert len({e.label for e in examples}) == len(Category)  # all categories covered
