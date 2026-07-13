"""Parser for Revolut's account statement CSV export.

Expected columns (Revolut app → statement → CSV):
Type, Product, Started Date, Completed Date, Description, Amount, Fee, Currency,
State, Balance.

Notes on the format:
- Amounts use a dot decimal separator; negative = money out.
- `Fee` is reported separately from `Amount`; we fold it into the amount so the
  unified model reflects what actually left the account.
- Only COMPLETED transactions are imported: pending rows change or disappear
  between exports, which would break idempotent re-imports.
"""

import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from bank_insights.core.hashing import TransactionDraft, finalize_batch
from bank_insights.core.models import Source, Transaction

_REQUIRED_COLUMNS = {"Started Date", "Completed Date", "Description", "Amount", "Currency", "State"}


class RevolutCsvError(ValueError):
    """Raised when a file does not look like a Revolut statement export."""


def _parse_date(value: str, *, row_num: int, column: str) -> date:
    # Revolut timestamps look like "2026-07-01 14:03:22"; the date part is ISO.
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").date()
    except ValueError as exc:
        raise RevolutCsvError(f"row {row_num}: bad {column} {value!r}") from exc


def _parse_amount(value: str, *, row_num: int, column: str) -> Decimal:
    try:
        return Decimal(value)
    except InvalidOperation as exc:
        raise RevolutCsvError(f"row {row_num}: bad {column} {value!r}") from exc


def parse_revolut_csv(path: Path) -> list[Transaction]:
    """Parse a Revolut CSV export into unified, hash-assigned transactions."""
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or not _REQUIRED_COLUMNS.issubset(reader.fieldnames):
            missing = _REQUIRED_COLUMNS - set(reader.fieldnames or [])
            raise RevolutCsvError(f"{path.name}: missing expected columns {sorted(missing)}")

        drafts: list[TransactionDraft] = []
        for row_num, row in enumerate(reader, start=2):  # header is line 1
            if row["State"].strip().upper() != "COMPLETED":
                continue
            amount = _parse_amount(row["Amount"], row_num=row_num, column="Amount")
            fee_raw = (row.get("Fee") or "").strip()
            if fee_raw:
                amount -= _parse_amount(fee_raw, row_num=row_num, column="Fee")
            description = row["Description"].strip()
            drafts.append(
                TransactionDraft(
                    source=Source.REVOLUT,
                    booking_date=_parse_date(
                        row["Completed Date"], row_num=row_num, column="Completed Date"
                    ),
                    value_date=_parse_date(
                        row["Started Date"], row_num=row_num, column="Started Date"
                    ),
                    amount=amount,
                    currency=row["Currency"].strip().upper(),
                    # Revolut has no separate counterparty column; for card payments
                    # the description is the merchant name, which is the best we have.
                    counterparty=description or None,
                    raw_description=description,
                )
            )
    return finalize_batch(drafts)
