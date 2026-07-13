"""Deterministic transaction identity for idempotent imports (CLAUDE.md rule 1).

Strategy:
- If the source assigns a stable external id, hash `source + external_id`.
- Otherwise fall back to a fingerprint of date + amount + currency + counterparty +
  raw description. Two genuinely distinct transactions can share that fingerprint
  (two identical coffees on the same day), so within one import batch we add an
  `occurrence` counter to the n-th identical row. CSV exports list transactions in a
  stable order, so re-importing the same (or an extended) export reproduces the same
  hashes — which is exactly what makes re-imports idempotent.
"""

import hashlib
from collections import Counter
from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from bank_insights.core.categories import Category
from bank_insights.core.models import Source, Transaction, normalize_description


class TransactionDraft(BaseModel):
    """A parsed transaction before identity is assigned.

    Connectors produce drafts; `finalize_batch` turns them into `Transaction`s with
    hashes. Split into two types so an unhashed transaction cannot reach storage.
    """

    external_id: str | None = None
    source: Source
    booking_date: date
    value_date: date | None = None
    amount: Decimal
    currency: str
    counterparty: str | None = None
    raw_description: str
    category: Category | None = None


def _canonical_amount(amount: Decimal) -> str:
    # Decimal("9.50") and Decimal("9.5") are equal but stringify differently;
    # normalize() + 'f' formatting gives one canonical, exponent-free form.
    return format(amount.normalize(), "f")


def _fingerprint(draft: TransactionDraft) -> str:
    return "|".join(
        [
            draft.source.value,
            "fp",
            draft.booking_date.isoformat(),
            _canonical_amount(draft.amount),
            draft.currency,
            draft.counterparty or "",
            draft.raw_description,
        ]
    )


def compute_hash(draft: TransactionDraft, occurrence: int = 0) -> str:
    """SHA-256 over the canonical identity string of a draft."""
    if draft.external_id:
        key = f"{draft.source.value}|id|{draft.external_id}"
    else:
        key = f"{_fingerprint(draft)}|{occurrence}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def finalize_batch(drafts: Sequence[TransactionDraft]) -> list[Transaction]:
    """Assign hashes to a batch of drafts, disambiguating identical rows by order.

    Must be called once per imported file: the occurrence counter is scoped to the
    batch, so identical rows within one export get distinct, stable hashes.
    """
    seen: Counter[str] = Counter()
    transactions: list[Transaction] = []
    for draft in drafts:
        if draft.external_id:
            occurrence = 0
        else:
            fp = _fingerprint(draft)
            occurrence = seen[fp]
            seen[fp] += 1
        transactions.append(
            Transaction(
                **draft.model_dump(),
                normalized_description=normalize_description(draft.raw_description),
                hash=compute_hash(draft, occurrence),
            )
        )
    return transactions
