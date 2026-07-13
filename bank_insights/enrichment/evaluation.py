"""Eval scoring: compare model predictions against hand-reviewed labels.

Kept free of any API calls so it is unit-testable; the network side lives in
scripts/run_eval.py.
"""

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel

from bank_insights.core.categories import Category


class EvalExample(BaseModel):
    """One labeled transaction from eval/eval_set.jsonl."""

    counterparty: str
    description: str
    amount: str  # kept as string end to end — Decimal semantics, JSON-safe
    currency: str
    label: Category


def load_eval_set(path: Path) -> list[EvalExample]:
    examples = [
        EvalExample.model_validate(json.loads(line))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if len(examples) < 100:
        raise ValueError(f"eval set has {len(examples)} examples; CLAUDE.md requires 100+")
    return examples


@dataclass(frozen=True)
class EvalScore:
    model: str
    total: int
    correct: int
    flagged: int
    confusions: tuple[tuple[str, str, int], ...]  # (expected, predicted, count)

    @property
    def accuracy(self) -> float:
        # Flagged predictions count as wrong: a model that dodges hard cases
        # by failing must not score better than one that answers them.
        return self.correct / self.total if self.total else 0.0


def score_predictions(
    model: str, examples: list[EvalExample], predictions: list[Category | None]
) -> EvalScore:
    if len(examples) != len(predictions):
        raise ValueError(f"{len(examples)} examples but {len(predictions)} predictions")
    correct = 0
    flagged = 0
    confusions: Counter[tuple[str, str]] = Counter()
    for example, predicted in zip(examples, predictions, strict=True):
        if predicted is None:
            flagged += 1
        elif predicted == example.label:
            correct += 1
        else:
            confusions[(example.label.value, predicted.value)] += 1
    top_confusions = tuple(
        (expected, predicted, count) for (expected, predicted), count in confusions.most_common(10)
    )
    return EvalScore(
        model=model,
        total=len(examples),
        correct=correct,
        flagged=flagged,
        confusions=top_confusions,
    )


def render_markdown_table(scores: list[EvalScore]) -> str:
    """The README results table (CLAUDE.md: publish accuracy as a table)."""
    lines = [
        "| Model | Accuracy | Correct | Flagged | Total |",
        "|---|---|---|---|---|",
    ]
    lines += [
        f"| {s.model} | {s.accuracy:.1%} | {s.correct} | {s.flagged} | {s.total} |"
        for s in sorted(scores, key=lambda s: s.accuracy, reverse=True)
    ]
    return "\n".join(lines)
