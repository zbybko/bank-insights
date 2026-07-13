"""Generate the synthetic demo dataset committed to the repo.

Everything here is fictional: merchant names are generic, IBANs use the official
test BLZ pattern, and amounts come from a seeded RNG. Deterministic (seed=42) so
regenerating produces byte-identical files and a clean git diff.

Run: python scripts/generate_demo_data.py
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "demo_data"
SEED = 42
START = date(2026, 5, 1)
DAYS = 60

MERCHANTS = [
    ("REWE Markt", "groceries", (-8, -85)),
    ("Lidl", "groceries", (-5, -60)),
    ("BVG Ticket App", "transport", (-3, -10)),
    ("Deutsche Bahn", "transport", (-15, -120)),
    ("Netflix.com", "subscriptions", (-13, -13)),
    ("Spotify AB", "subscriptions", (-11, -11)),
    ("Cafe Sonnenschein", "restaurants", (-4, -25)),
    ("Pizzeria Bella Vista", "restaurants", (-12, -45)),
    ("Apotheke am Markt", "health", (-6, -40)),
    ("Zalando SE", "shopping", (-25, -140)),
]


def _amount(rng: random.Random, low: int, high: int) -> str:
    cents = rng.randrange(low * 100, high * 100) if low < high else low * 100
    return f"{cents / 100:.2f}"  # formatting only — parsers re-read this as Decimal


def generate_revolut(rng: random.Random) -> list[dict[str, str]]:
    rows = []
    for day_offset in range(DAYS):
        d = START + timedelta(days=day_offset)
        for merchant, _, (high, low) in rng.sample(MERCHANTS, k=rng.randint(0, 2)):
            ts = f"{d.isoformat()} {rng.randint(8, 21):02d}:{rng.randint(0, 59):02d}:00"
            rows.append(
                {
                    "Type": "CARD_PAYMENT",
                    "Product": "Current",
                    "Started Date": ts,
                    "Completed Date": ts,
                    "Description": merchant,
                    "Amount": _amount(rng, low, high),
                    "Fee": "0.00",
                    "Currency": "EUR",
                    "State": "COMPLETED",
                    "Balance": "",
                }
            )
        if d.day == 25:  # monthly salary
            ts = f"{d.isoformat()} 09:00:00"
            rows.append(
                {
                    "Type": "TRANSFER",
                    "Product": "Current",
                    "Started Date": ts,
                    "Completed Date": ts,
                    "Description": "Salary Musterfirma GmbH",
                    "Amount": "3200.00",
                    "Fee": "0.00",
                    "Currency": "EUR",
                    "State": "COMPLETED",
                    "Balance": "",
                }
            )
    # One pending row: importers must skip it.
    rows.append(
        {
            "Type": "CARD_PAYMENT",
            "Product": "Current",
            "Started Date": f"{(START + timedelta(days=DAYS)).isoformat()} 10:00:00",
            "Completed Date": "",
            "Description": "Pending Coffee Corner",
            "Amount": "-3.50",
            "Fee": "0.00",
            "Currency": "EUR",
            "State": "PENDING",
            "Balance": "",
        }
    )
    return rows


def generate_sparkasse(rng: random.Random) -> list[dict[str, str]]:
    rows = []
    for day_offset in range(0, DAYS, 2):
        d = START + timedelta(days=day_offset)
        merchant, _, (high, low) = MERCHANTS[rng.randrange(len(MERCHANTS))]
        amount = _amount(rng, low, high).replace(".", ",")
        rows.append(
            {
                "Auftragskonto": "DE00 1234 5678 0000 0000 00",
                "Buchungstag": d.strftime("%d.%m.%y"),
                "Valutadatum": d.strftime("%d.%m.%y"),
                "Buchungstext": "KARTENZAHLUNG",
                "Verwendungszweck": f"{merchant} Kauf {d.strftime('%d.%m')}",
                "Beguenstigter/Zahlungspflichtiger": merchant,
                "Kontonummer/IBAN": "DE00987654320000000000",
                "BIC (SWIFT-Code)": "TESTDE00XXX",
                "Betrag": amount,
                "Waehrung": "EUR",
                "Info": "Umsatz gebucht",
            }
        )
        if d.day == 1:  # monthly rent
            rows.append(
                {
                    "Auftragskonto": "DE00 1234 5678 0000 0000 00",
                    "Buchungstag": d.strftime("%d.%m.%y"),
                    "Valutadatum": d.strftime("%d.%m.%y"),
                    "Buchungstext": "DAUERAUFTRAG",
                    "Verwendungszweck": "Miete Musterstrasse 1",
                    "Beguenstigter/Zahlungspflichtiger": "Hausverwaltung Muster GmbH",
                    "Kontonummer/IBAN": "DE00111122220000000000",
                    "BIC (SWIFT-Code)": "TESTDE00XXX",
                    "Betrag": "-1150,00",
                    "Waehrung": "EUR",
                    "Info": "Umsatz gebucht",
                }
            )
    return rows


def write_csv(path: Path, rows: list[dict[str, str]], delimiter: str = ",") -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=delimiter)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    rng = random.Random(SEED)
    write_csv(OUT_DIR / "revolut_demo.csv", generate_revolut(rng))
    write_csv(OUT_DIR / "sparkasse_demo.csv", generate_sparkasse(rng), delimiter=";")
    print(f"demo data written to {OUT_DIR}")


if __name__ == "__main__":
    main()
