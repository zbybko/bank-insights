"""Shared fixtures: sample CSV files written to a temp dir (pytest's tmp_path).

Fixtures are pytest's dependency injection: declare a parameter with a fixture's
name and pytest builds and passes it — no imports or setup/teardown boilerplate.
All data here is synthetic (CLAUDE.md rule 2).
"""

from pathlib import Path

import pytest

REVOLUT_CSV = """\
Type,Product,Started Date,Completed Date,Description,Amount,Fee,Currency,State,Balance
CARD_PAYMENT,Current,2026-07-01 09:15:00,2026-07-02 09:15:00,REWE Markt,-23.45,0.00,EUR,COMPLETED,976.55
CARD_PAYMENT,Current,2026-07-01 12:00:00,2026-07-01 12:00:00,Cafe Sonnenschein,-4.50,0.00,EUR,COMPLETED,972.05
CARD_PAYMENT,Current,2026-07-01 15:30:00,2026-07-01 15:30:00,Cafe Sonnenschein,-4.50,0.00,EUR,COMPLETED,967.55
TRANSFER,Current,2026-07-03 10:00:00,2026-07-03 10:00:00,ATM Withdrawal,-100.00,1.50,EUR,COMPLETED,866.05
CARD_PAYMENT,Current,2026-07-04 08:00:00,,Pending Coffee,-3.00,0.00,EUR,PENDING,
"""

SPARKASSE_CSV = """\
"Auftragskonto";"Buchungstag";"Valutadatum";"Buchungstext";"Verwendungszweck";"Beguenstigter/Zahlungspflichtiger";"Kontonummer/IBAN";"BIC (SWIFT-Code)";"Betrag";"Waehrung";"Info"
"DE00123456780000000000";"01.07.26";"01.07.26";"KARTENZAHLUNG";"REWE SAGT DANKE 44120000 12.07 NR.5375**1234";"REWE Markt GmbH";"DE00987654320000000000";"TESTDE00XXX";"-23,45";"EUR";"Umsatz gebucht"
"DE00123456780000000000";"01.07.26";"02.07.26";"DAUERAUFTRAG";"Miete Musterstrasse 1";"Hausverwaltung Muster GmbH";"DE00111122220000000000";"TESTDE00XXX";"-1.150,00";"EUR";"Umsatz gebucht"
"DE00123456780000000000";"03.07.26";"03.07.26";"GUTSCHRIFT";"Gehalt Juli";"Musterfirma GmbH";"DE00333344440000000000";"TESTDE00XXX";"3.200,00";"EUR";"Umsatz gebucht"
"""


@pytest.fixture
def revolut_csv(tmp_path: Path) -> Path:
    path = tmp_path / "revolut.csv"
    path.write_text(REVOLUT_CSV, encoding="utf-8")
    return path


@pytest.fixture
def sparkasse_csv(tmp_path: Path) -> Path:
    path = tmp_path / "sparkasse.csv"
    # latin-1 on purpose: real Sparkasse exports usually are, and the parser
    # must survive the encoding fallback path.
    path.write_text(SPARKASSE_CSV, encoding="latin-1")
    return path
