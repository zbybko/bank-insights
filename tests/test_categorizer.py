"""Retry-then-flag behavior, tested with a fake LLM — no network involved."""

from datetime import date
from decimal import Decimal

from bank_insights.core.categories import Category
from bank_insights.core.hashing import TransactionDraft, finalize_batch
from bank_insights.core.models import Source, Transaction
from bank_insights.enrichment.categorizer import SYSTEM_PROMPT, Categorizer, build_user_prompt
from bank_insights.enrichment.llm import LlmError, LlmUsage
from bank_insights.enrichment.schema import CategorizationResult

_OK = CategorizationResult(category=Category.GROCERIES, confidence=0.9, reasoning="supermarket")


class FakeLlm:
    """Satisfies the StructuredLlm protocol; scripts failures per call."""

    def __init__(self, outcomes: list[CategorizationResult | LlmError]) -> None:
        self._outcomes = outcomes
        self.calls = 0

    def categorize_once(
        self, model: str, system_prompt: str, user_prompt: str
    ) -> tuple[CategorizationResult, LlmUsage]:
        outcome = self._outcomes[self.calls]
        self.calls += 1
        if isinstance(outcome, LlmError):
            raise outcome
        return outcome, LlmUsage(input_tokens=100, output_tokens=20)


def _tx() -> Transaction:
    draft = TransactionDraft(
        source=Source.REVOLUT,
        booking_date=date(2026, 7, 1),
        amount=Decimal("-23.45"),
        currency="EUR",
        counterparty="REWE Markt",
        raw_description="REWE Markt",
    )
    return finalize_batch([draft])[0]


def test_success_on_first_attempt() -> None:
    llm = FakeLlm([_OK])
    outcome = Categorizer(llm, model="test").categorize(_tx())
    assert outcome.result == _OK
    assert outcome.attempts == 1
    assert not outcome.needs_review


def test_retries_once_then_succeeds() -> None:
    llm = FakeLlm([LlmError("refusal"), _OK])
    outcome = Categorizer(llm, model="test").categorize(_tx())
    assert outcome.result == _OK
    assert outcome.attempts == 2
    assert llm.calls == 2


def test_two_failures_flag_for_review_not_crash() -> None:
    llm = FakeLlm([LlmError("bad output"), LlmError("bad output again")])
    outcome = Categorizer(llm, model="test").categorize(_tx())
    assert outcome.needs_review
    assert outcome.result is None
    assert outcome.flagged_reason == "bad output again"
    assert llm.calls == 2  # exactly one retry — never more


def test_batch_survives_flagged_items() -> None:
    llm = FakeLlm([LlmError("x"), LlmError("y"), _OK])
    outcomes = Categorizer(llm, model="test").categorize_batch([_tx(), _tx()])
    assert [o.needs_review for o in outcomes] == [True, False]


def test_prompt_contains_all_signal_fields() -> None:
    prompt = build_user_prompt(_tx())
    assert "REWE Markt" in prompt
    assert "-23.45 EUR" in prompt


def test_system_prompt_lists_every_category() -> None:
    for category in Category:
        assert category.value in SYSTEM_PROMPT
