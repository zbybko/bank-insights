"""Unified transaction model.

Every connector, no matter how messy its source format, must produce this model.
Money is Decimal end to end: floats cannot represent 0.10 exactly, and rounding
errors in financial data are a correctness bug, not a cosmetic one.
"""

import re
from datetime import date
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, field_validator

from bank_insights.core.categories import Category


class Source(StrEnum):
    """Where a transaction was imported from."""

    REVOLUT = "revolut"
    SPARKASSE = "sparkasse"


_WHITESPACE = re.compile(r"\s+")
# Card-payment noise commonly embedded in descriptions: masked PANs, dates, and
# terminal reference codes add entropy without meaning, and they break both
# grouping-by-merchant and LLM categorization if left in.
_CARD_NOISE = re.compile(
    r"""
    \b\d{4}[-*]{2,}\d{4}\b      # masked card numbers like 5375**1234
    | \b\d{2}\.\d{2}(\.\d{2,4})?\b  # embedded dates 12.07 / 12.07.2026
    | \bNR\.?\s*\d+\b           # terminal/receipt numbers
    """,
    re.VERBOSE | re.IGNORECASE,
)


def normalize_description(raw: str) -> str:
    """Collapse whitespace and strip card-payment noise from a raw description.

    The raw description is always preserved on the model; this normalized form is
    what grouping and categorization operate on.
    """
    cleaned = _CARD_NOISE.sub(" ", raw)
    return _WHITESPACE.sub(" ", cleaned).strip()


class Transaction(BaseModel):
    """A single bank transaction in the unified schema.

    `hash` is the deterministic identity used for deduplication (see core/hashing.py);
    `id` is the database primary key, absent until the row is persisted.
    """

    # frozen=True makes instances immutable (like Object.freeze, but enforced),
    # which rules out a whole class of "someone mutated the amount later" bugs.
    model_config = ConfigDict(frozen=True)

    id: int | None = None
    external_id: str | None = None
    source: Source
    booking_date: date
    value_date: date | None = None
    amount: Decimal
    currency: str
    counterparty: str | None = None
    raw_description: str
    normalized_description: str
    category: Category | None = None
    hash: str

    @field_validator("amount", mode="before")
    @classmethod
    def reject_float_amounts(cls, v: object) -> object:
        """Fail loudly if a connector ever passes a float.

        Pydantic would happily coerce float -> Decimal, silently importing the
        float's representation error into our "money is exact" guarantee.
        """
        if isinstance(v, float):
            raise ValueError("amount must be Decimal or str, never float")
        return v

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        if not re.fullmatch(r"[A-Z]{3}", v):
            raise ValueError(f"currency must be a 3-letter ISO 4217 code, got {v!r}")
        return v
