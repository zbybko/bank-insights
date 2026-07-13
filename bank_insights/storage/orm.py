"""SQLAlchemy ORM mapping for the transactions table.

Why a custom Decimal type: SQLite has no native DECIMAL — SQLAlchemy's Numeric
falls back to storing floats there, which would quietly break the "money is always
Decimal, never float" rule at the storage boundary. We store the canonical string
form in a TEXT column instead: exact, portable, and human-readable in the DB file.
"""

from datetime import date
from decimal import Decimal

from sqlalchemy import Date, Integer, String, Text, TypeDecorator
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class DecimalText(TypeDecorator[Decimal]):
    """Store Decimal as exact TEXT in SQLite (like a custom serializer in an ORM)."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: Decimal | None, dialect: Dialect) -> str | None:
        if value is None:
            return None
        if not isinstance(value, Decimal):
            raise TypeError(f"amount must be Decimal, got {type(value).__name__}")
        return format(value, "f")

    def process_result_value(self, value: str | None, dialect: Dialect) -> Decimal | None:
        return None if value is None else Decimal(value)


class Base(DeclarativeBase):
    pass


class TransactionRow(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # The dedup identity: a unique index makes idempotency a database guarantee,
    # not just application logic.
    hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    external_id: Mapped[str | None] = mapped_column(String(128))
    source: Mapped[str] = mapped_column(String(32), index=True)
    booking_date: Mapped[date] = mapped_column(Date, index=True)
    value_date: Mapped[date | None] = mapped_column(Date)
    amount: Mapped[Decimal] = mapped_column(DecimalText)
    currency: Mapped[str] = mapped_column(String(3))
    counterparty: Mapped[str | None] = mapped_column(String(256))
    raw_description: Mapped[str] = mapped_column(Text)
    normalized_description: Mapped[str] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(32))
