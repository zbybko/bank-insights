from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from bank_insights.connectors.sparkasse_csv import (
    SparkasseCsvError,
    parse_german_amount,
    parse_sparkasse_csv,
)
from bank_insights.core.models import Source


def test_parses_all_rows(sparkasse_csv: Path) -> None:
    txs = parse_sparkasse_csv(sparkasse_csv)
    assert len(txs) == 3
    assert all(tx.source == Source.SPARKASSE for tx in txs)


def test_german_amount_format(sparkasse_csv: Path) -> None:
    txs = parse_sparkasse_csv(sparkasse_csv)
    amounts = {tx.amount for tx in txs}
    assert Decimal("-23.45") in amounts
    assert Decimal("-1150.00") in amounts  # thousands dot + decimal comma
    assert Decimal("3200.00") in amounts


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("-9,50", Decimal("-9.50")),
        ("1.234,56", Decimal("1234.56")),
        ("0,00", Decimal("0.00")),
    ],
)
def test_parse_german_amount(raw: str, expected: Decimal) -> None:
    assert parse_german_amount(raw) == expected


def test_german_dates(sparkasse_csv: Path) -> None:
    rent = next(tx for tx in parse_sparkasse_csv(sparkasse_csv) if "Miete" in tx.raw_description)
    assert rent.booking_date == date(2026, 7, 1)
    assert rent.value_date == date(2026, 7, 2)


def test_counterparty_extracted(sparkasse_csv: Path) -> None:
    txs = parse_sparkasse_csv(sparkasse_csv)
    assert txs[0].counterparty == "REWE Markt GmbH"


def test_card_noise_stripped_from_normalized_description(sparkasse_csv: Path) -> None:
    rewe = next(tx for tx in parse_sparkasse_csv(sparkasse_csv) if "REWE" in tx.raw_description)
    # masked PAN, embedded date and NR. reference must be gone; merchant must remain
    assert "5375" not in rewe.normalized_description
    assert "12.07" not in rewe.normalized_description
    assert "REWE" in rewe.normalized_description


def test_rejects_non_sparkasse_file(tmp_path: Path) -> None:
    bogus = tmp_path / "bogus.csv"
    bogus.write_text("a;b;c\n1;2;3\n", encoding="utf-8")
    with pytest.raises(SparkasseCsvError, match="missing expected columns"):
        parse_sparkasse_csv(bogus)
