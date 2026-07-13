"""Parser for Sparkasse's CSV-CAMT export (online banking → Umsätze → Export CSV-CAMT).

Format quirks this parser absorbs so the rest of the codebase never sees them:
- Semicolon-separated, every field quoted.
- German number format: "-9,50" (comma decimal separator, optional dot thousands).
- Dates as DD.MM.YY (two-digit year).
- Encoding is usually ISO-8859-1 (latin-1), sometimes UTF-8 — we try UTF-8 first
  and fall back, because latin-1 decodes any byte sequence and would silently
  mangle UTF-8 umlauts if tried first.
"""

import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from bank_insights.core.hashing import TransactionDraft, finalize_batch
from bank_insights.core.models import Source, Transaction

_REQUIRED_COLUMNS = {"Buchungstag", "Verwendungszweck", "Betrag", "Waehrung"}
_COUNTERPARTY_COLUMN = "Beguenstigter/Zahlungspflichtiger"


class SparkasseCsvError(ValueError):
    """Raised when a file does not look like a Sparkasse CSV-CAMT export."""


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1")


def _parse_german_date(value: str, *, row_num: int, column: str) -> date:
    for fmt in ("%d.%m.%y", "%d.%m.%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    raise SparkasseCsvError(f"row {row_num}: bad {column} {value!r}")


def parse_german_amount(value: str) -> Decimal:
    """Convert '1.234,56' / '-9,50' into a Decimal."""
    normalized = value.strip().replace(".", "").replace(",", ".")
    try:
        return Decimal(normalized)
    except InvalidOperation as exc:
        raise SparkasseCsvError(f"bad amount {value!r}") from exc


def parse_sparkasse_csv(path: Path) -> list[Transaction]:
    """Parse a Sparkasse CSV-CAMT export into unified, hash-assigned transactions."""
    lines = _read_text(path).splitlines()
    reader = csv.DictReader(lines, delimiter=";")
    if reader.fieldnames is None or not _REQUIRED_COLUMNS.issubset(reader.fieldnames):
        missing = _REQUIRED_COLUMNS - set(reader.fieldnames or [])
        raise SparkasseCsvError(f"{path.name}: missing expected columns {sorted(missing)}")

    drafts: list[TransactionDraft] = []
    for row_num, row in enumerate(reader, start=2):
        purpose = (row.get("Verwendungszweck") or "").strip()
        counterparty = (row.get(_COUNTERPARTY_COLUMN) or "").strip()
        value_date_raw = (row.get("Valutadatum") or "").strip()
        drafts.append(
            TransactionDraft(
                source=Source.SPARKASSE,
                booking_date=_parse_german_date(
                    row["Buchungstag"], row_num=row_num, column="Buchungstag"
                ),
                value_date=(
                    _parse_german_date(value_date_raw, row_num=row_num, column="Valutadatum")
                    if value_date_raw
                    else None
                ),
                amount=parse_german_amount(row["Betrag"]),
                currency=(row["Waehrung"].strip().upper() or "EUR"),
                counterparty=counterparty or None,
                # Keep the counterparty in the raw description too: for SEPA rows the
                # purpose line alone ("Dauerauftrag") is often meaningless without it.
                raw_description=f"{counterparty} {purpose}".strip(),
            )
        )
    return finalize_batch(drafts)
