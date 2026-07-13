"""Run the categorization eval against one or more models (ADR 0004).

Requires OPENAI_API_KEY in .env. Not run in CI — costs money; results are
committed to the README table by hand after review.

Usage:
    python scripts/run_eval.py --models gpt-5-mini,gpt-5.1
"""

import argparse
from datetime import date
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

from bank_insights.core.categories import Category
from bank_insights.core.hashing import TransactionDraft, finalize_batch
from bank_insights.core.models import Source, Transaction
from bank_insights.enrichment.categorizer import Categorizer
from bank_insights.enrichment.evaluation import (
    EvalExample,
    load_eval_set,
    render_markdown_table,
    score_predictions,
)
from bank_insights.enrichment.llm import OpenAiLlm

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EVAL_SET = PROJECT_ROOT / "eval" / "eval_set.jsonl"


def to_transaction(example: EvalExample) -> Transaction:
    draft = TransactionDraft(
        source=Source.REVOLUT,  # source is irrelevant to categorization
        booking_date=date(2026, 7, 1),
        amount=Decimal(example.amount),
        currency=example.currency,
        counterparty=example.counterparty,
        raw_description=f"{example.counterparty} {example.description}",
    )
    return finalize_batch([draft])[0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", required=True, help="comma-separated model ids")
    args = parser.parse_args()

    load_dotenv()
    examples = load_eval_set(EVAL_SET)
    llm = OpenAiLlm()
    scores = []
    for model in args.models.split(","):
        model = model.strip()
        print(f"evaluating {model} on {len(examples)} examples...")
        categorizer = Categorizer(llm, model=model)
        predictions: list[Category | None] = []
        tokens_in = tokens_out = 0
        for i, example in enumerate(examples, 1):
            outcome = categorizer.categorize(to_transaction(example))
            predictions.append(outcome.result.category if outcome.result else None)
            tokens_in += outcome.usage.input_tokens
            tokens_out += outcome.usage.output_tokens
            if i % 20 == 0:
                print(f"  {i}/{len(examples)}")
        score = score_predictions(model, examples, predictions)
        scores.append(score)
        print(
            f"  {model}: accuracy {score.accuracy:.1%}, flagged {score.flagged}, "
            f"tokens {tokens_in} in / {tokens_out} out"
        )
        if score.confusions:
            print("  top confusions (expected -> predicted):")
            for expected, predicted, count in score.confusions[:5]:
                print(f"    {expected} -> {predicted}: {count}")

    print("\nREADME table:\n")
    print(render_markdown_table(scores))


if __name__ == "__main__":
    main()
