"""Categorization with the retry-then-flag rule (CLAUDE.md).

An invalid or failed model response is retried exactly once; a second failure
flags the transaction for manual review. Flagged is a first-class outcome, not
an exception: a batch run must finish and report, never crash halfway or —
worse — silently accept garbage.
"""

from dataclasses import dataclass

from bank_insights.core.categories import CATEGORY_DESCRIPTIONS
from bank_insights.core.models import Transaction
from bank_insights.enrichment.llm import LlmError, LlmUsage, StructuredLlm
from bank_insights.enrichment.schema import CategorizationResult

SYSTEM_PROMPT = (
    "You are a bank transaction categorizer. Assign exactly one category to the "
    "transaction using these definitions:\n"
    + "\n".join(f"- {cat.value}: {desc}" for cat, desc in CATEGORY_DESCRIPTIONS.items())
    + "\nBase your decision on the counterparty and description. The amount sign "
    "matters: positive amounts are usually income or transfers. If genuinely "
    "ambiguous, pick the most likely category and lower your confidence."
)


def build_user_prompt(tx: Transaction) -> str:
    return (
        f"counterparty: {tx.counterparty or 'unknown'}\n"
        f"description: {tx.normalized_description}\n"
        f"amount: {tx.amount} {tx.currency}"
    )


@dataclass(frozen=True)
class CategorizationOutcome:
    """Result for one transaction: either a validated result, or flagged for review."""

    tx_hash: str
    result: CategorizationResult | None
    flagged_reason: str | None
    usage: LlmUsage
    attempts: int

    @property
    def needs_review(self) -> bool:
        return self.result is None


class Categorizer:
    def __init__(self, llm: StructuredLlm, model: str, max_attempts: int = 2) -> None:
        self._llm = llm
        self._model = model
        self._max_attempts = max_attempts

    def categorize(self, tx: Transaction) -> CategorizationOutcome:
        # A failed call raises before usage is known, so only successful calls
        # report tokens here; per-run cost accounting is issue #6's job.
        user_prompt = build_user_prompt(tx)
        last_error = "no attempts made"
        for attempt in range(1, self._max_attempts + 1):
            try:
                result, usage = self._llm.categorize_once(self._model, SYSTEM_PROMPT, user_prompt)
            except LlmError as exc:
                last_error = str(exc)
                continue
            return CategorizationOutcome(
                tx_hash=tx.hash,
                result=result,
                flagged_reason=None,
                usage=usage,
                attempts=attempt,
            )
        return CategorizationOutcome(
            tx_hash=tx.hash,
            result=None,
            flagged_reason=last_error,
            usage=LlmUsage(0, 0),
            attempts=self._max_attempts,
        )

    def categorize_batch(self, transactions: list[Transaction]) -> list[CategorizationOutcome]:
        return [self.categorize(tx) for tx in transactions]
