from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from bank_insights.connectors.revolut_csv import RevolutCsvError, parse_revolut_csv
from bank_insights.core.models import Source


def test_parses_completed_transactions_only(revolut_csv: Path) -> None:
    txs = parse_revolut_csv(revolut_csv)
    assert len(txs) == 4  # the PENDING row is skipped
    assert all(tx.source == Source.REVOLUT for tx in txs)


def test_amount_is_exact_decimal(revolut_csv: Path) -> None:
    txs = parse_revolut_csv(revolut_csv)
    assert txs[0].amount == Decimal("-23.45")
    assert isinstance(txs[0].amount, Decimal)


def test_fee_is_folded_into_amount(revolut_csv: Path) -> None:
    atm = next(tx for tx in parse_revolut_csv(revolut_csv) if "ATM" in tx.raw_description)
    assert atm.amount == Decimal("-101.50")  # -100.00 amount minus 1.50 fee


def test_booking_and_value_dates(revolut_csv: Path) -> None:
    txs = parse_revolut_csv(revolut_csv)
    assert txs[0].booking_date == date(2026, 7, 2)  # Completed Date
    assert txs[0].value_date == date(2026, 7, 1)  # Started Date


def test_rejects_non_revolut_file(tmp_path: Path) -> None:
    bogus = tmp_path / "bogus.csv"
    bogus.write_text("a,b,c\n1,2,3\n", encoding="utf-8")
    with pytest.raises(RevolutCsvError, match="missing expected columns"):
        parse_revolut_csv(bogus)
