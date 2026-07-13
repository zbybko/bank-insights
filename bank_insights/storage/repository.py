"""Repository: the only place that writes transactions to the database.

Idempotency contract (CLAUDE.md rule 1): importing the same batch any number of
times inserts each transaction exactly once. Rows are matched by their
deterministic hash, which is enforced by a unique index — so even a race or a bug
upstream cannot create duplicates, it can only fail loudly.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from bank_insights.core.categories import Category
from bank_insights.core.models import Source, Transaction
from bank_insights.storage.orm import TransactionRow


@dataclass(frozen=True)
class ImportResult:
    inserted: int
    skipped_existing: int


def _to_row(tx: Transaction) -> TransactionRow:
    return TransactionRow(
        hash=tx.hash,
        external_id=tx.external_id,
        source=tx.source.value,
        booking_date=tx.booking_date,
        value_date=tx.value_date,
        amount=tx.amount,
        currency=tx.currency,
        counterparty=tx.counterparty,
        raw_description=tx.raw_description,
        normalized_description=tx.normalized_description,
        category=tx.category.value if tx.category else None,
    )


def _to_model(row: TransactionRow) -> Transaction:
    return Transaction(
        id=row.id,
        external_id=row.external_id,
        source=Source(row.source),
        booking_date=row.booking_date,
        value_date=row.value_date,
        amount=row.amount,
        currency=row.currency,
        counterparty=row.counterparty,
        raw_description=row.raw_description,
        normalized_description=row.normalized_description,
        category=Category(row.category) if row.category else None,
        hash=row.hash,
    )


class TransactionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def import_batch(self, transactions: list[Transaction]) -> ImportResult:
        """Insert new transactions, silently skipping ones already stored."""
        hashes = [tx.hash for tx in transactions]
        existing: set[str] = set(
            self._session.scalars(
                select(TransactionRow.hash).where(TransactionRow.hash.in_(hashes))
            )
        )
        inserted = 0
        for tx in transactions:
            if tx.hash in existing:
                continue
            self._session.add(_to_row(tx))
            existing.add(tx.hash)  # guard against duplicate hashes inside one batch
            inserted += 1
        self._session.commit()
        return ImportResult(inserted=inserted, skipped_existing=len(transactions) - inserted)

    def all_transactions(self) -> list[Transaction]:
        rows = self._session.scalars(
            select(TransactionRow).order_by(TransactionRow.booking_date, TransactionRow.id)
        )
        return [_to_model(row) for row in rows]

    def count(self) -> int:
        return len(self._session.scalars(select(TransactionRow.id)).all())
