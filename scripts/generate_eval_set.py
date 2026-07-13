"""Generate the labeled synthetic eval set (eval/eval_set.jsonl).

Labels come from the template each example was generated from ("labels by
construction"); the hand-review pass (issue #3) then checks every label against
the category definitions in core/categories.py and fixes disagreements. Both the
prompt and the reviewer work from those same definitions — otherwise "accuracy"
would measure prompt/label disagreement, not model quality.

Deterministic (seed=7): regenerating must produce byte-identical output, which CI
verifies. Deliberately includes ambiguous cases (PayPal prefixes, Amazon, airline
food) — an eval set of easy cases would tell us nothing about model differences.

Run: python scripts/generate_eval_set.py
"""

import json
import random
from pathlib import Path

from bank_insights.core.categories import Category

OUT_PATH = Path(__file__).resolve().parent.parent / "eval" / "eval_set.jsonl"
SEED = 7

# (counterparty, description) templates per category. All synthetic.
TEMPLATES: dict[Category, list[tuple[str, str]]] = {
    Category.GROCERIES: [
        ("REWE Markt GmbH", "REWE SAGT DANKE Kartenzahlung"),
        ("Lidl Vertriebs GmbH", "LIDL DANKT Kartenzahlung"),
        ("EDEKA Neukauf", "EDEKA Einkauf Kartenzahlung"),
        ("Asia Markt Dong", "Lebensmittel Einkauf"),
    ],
    Category.RESTAURANTS: [
        ("Pizzeria Bella Vista", "Restaurant Rechnung"),
        ("Cafe Sonnenschein", "Kartenzahlung Gastro"),
        ("Lieferando.de", "Bestellung Sushi Palace"),
        ("Burgermeister GmbH", "Kartenzahlung"),
    ],
    Category.TRANSPORT: [
        ("BVG Berliner Verkehrsbetriebe", "Ticket App Einzelfahrt"),
        ("Deutsche Bahn AG", "DB Fernverkehr Fahrkarte"),
        ("Bolt Operations", "Bolt Fahrt Innenstadt"),
        ("Shell Tankstelle", "Kraftstoff Kartenzahlung"),
    ],
    Category.HOUSING: [
        ("Hausverwaltung Muster GmbH", "Miete Musterstrasse 1 Dauerauftrag"),
        ("Wohnbau Genossenschaft", "Kaltmiete plus Nebenkosten"),
        ("HUK Coburg", "Hausratversicherung Jahresbeitrag"),
        ("Vermieter Schulze", "Miete Juli inkl. Stellplatz"),
    ],
    Category.UTILITIES: [
        ("Vattenfall Europe Sales", "Abschlag Strom"),
        ("GASAG AG", "Abschlag Erdgas"),
        ("Telekom Deutschland GmbH", "Rechnung Festnetz Internet"),
        ("Vodafone GmbH", "Mobilfunk Rechnung"),
    ],
    Category.SUBSCRIPTIONS: [
        ("Netflix International", "Netflix.com Mitgliedschaft"),
        ("Spotify AB", "Spotify Premium"),
        ("PAYPAL *ADOBE", "Creative Cloud Abo"),
        ("Apple Services", "iCloud Speicher 200GB"),
    ],
    Category.HEALTH: [
        ("Apotheke am Markt", "Kartenzahlung Apotheke"),
        ("Techniker Krankenkasse", "Beitrag freiwillige Versicherung"),
        ("Urban Sports Club", "Mitgliedschaft L"),
        ("Zahnarztpraxis Dr. Weber", "Rechnung Zahnreinigung"),
    ],
    Category.SHOPPING: [
        ("Zalando SE", "Bestellung Bekleidung"),
        ("Amazon EU S.a.r.L.", "Amazon Marketplace Bestellung"),
        ("MediaMarkt", "Kartenzahlung Elektronik"),
        ("IKEA Deutschland", "Einrichtung Kartenzahlung"),
    ],
    Category.TRAVEL: [
        ("Ryanair Ltd", "Flugbuchung FR Buchungscode"),
        ("Booking.com BV", "Hotel Reservierung Prag"),
        ("Airbnb Payments", "Unterkunft Wochenende"),
        ("Lufthansa AG", "Flugticket Economy"),
    ],
    Category.ENTERTAINMENT: [
        ("CineStar Kino", "Kinokarten Kartenzahlung"),
        ("PAYPAL *STEAM GAMES", "Steam Purchase"),
        ("Eventim AG", "Konzertkarten Bestellung"),
        ("Nintendo of Europe", "eShop Guthaben"),
    ],
    Category.EDUCATION: [
        ("Udemy Inc", "Kurs Python fuer Fortgeschrittene"),
        ("Thalia Buchhandlung", "Fachbuch Kartenzahlung"),
        ("Volkshochschule Mitte", "Kursgebuehr Deutsch B2"),
        ("Coursera Inc", "Jahresabo Spezialisierung"),
    ],
    Category.LOAN_PAYMENT: [
        ("Santander Consumer Bank", "Ratenkredit Vertrag Rate 14 von 36"),
        ("ING DiBa AG", "Kreditrate Autofinanzierung"),
        ("Klarna Bank AB", "Ratenkauf Rate 3 von 6"),
        ("Targobank AG", "Darlehensrate monatlich"),
    ],
    Category.FEES: [
        ("Sparkasse Berlin", "Entgeltabrechnung Kontofuehrung"),
        ("Revolut Ltd", "Metal plan fee"),
        ("Sparkasse Berlin", "Entgelt Kreditkarte Jahrespreis"),
        ("Barclays Bank", "Zinsbelastung Verfuegungsrahmen"),
    ],
    Category.INCOME: [
        ("Musterfirma GmbH", "Gehalt Lohn Abrechnung"),
        ("Finanzamt Berlin", "Steuererstattung Einkommensteuer"),
        ("Kunde Weber Consulting", "Rechnung 2026-014 Freelance"),
        ("Amazon EU S.a.r.L.", "Erstattung Ruecksendung"),
    ],
    Category.TRANSFER: [
        ("Max Mustermann", "Eigenuebertrag Sparkonto"),
        ("Sparkasse Geldautomat", "Bargeldauszahlung GA"),
        ("Revolut Ltd", "Top-Up via bank transfer"),
        ("Trade Republic Bank", "Uebertrag Verrechnungskonto"),
    ],
    Category.OTHER: [
        ("Stadt Berlin Buergeramt", "Gebuehr Personalausweis"),
        ("Deutsche Post AG", "Porto Einschreiben"),
        ("Fundgrube Kiezflohmarkt", "Kartenzahlung"),
        ("Tierarztpraxis Nord", "Behandlung Kater Findus"),
    ],
}

# Realistic per-category amount ranges in cents; INCOME positive.
AMOUNT_RANGES: dict[Category, tuple[int, int]] = {
    Category.GROCERIES: (-9000, -400),
    Category.RESTAURANTS: (-6000, -350),
    Category.TRANSPORT: (-12000, -290),
    Category.HOUSING: (-160000, -45000),
    Category.UTILITIES: (-18000, -2000),
    Category.SUBSCRIPTIONS: (-3000, -500),
    Category.HEALTH: (-15000, -500),
    Category.SHOPPING: (-25000, -900),
    Category.TRAVEL: (-60000, -3000),
    Category.ENTERTAINMENT: (-9000, -700),
    Category.EDUCATION: (-20000, -1200),
    Category.LOAN_PAYMENT: (-40000, -9000),
    Category.FEES: (-1500, -100),
    Category.INCOME: (15000, 350000),
    Category.TRANSFER: (-50000, -2000),
    Category.OTHER: (-8000, -300),
}

VARIANTS_PER_TEMPLATE = 2  # 16 categories x 4 templates x 2 = 128 examples


def main() -> None:
    rng = random.Random(SEED)
    OUT_PATH.parent.mkdir(exist_ok=True)
    lines = []
    for category, templates in TEMPLATES.items():
        low, high = AMOUNT_RANGES[category]
        for counterparty, description in templates:
            for _ in range(VARIANTS_PER_TEMPLATE):
                cents = rng.randrange(low, high)
                lines.append(
                    json.dumps(
                        {
                            "counterparty": counterparty,
                            "description": description,
                            "amount": f"{cents / 100:.2f}",
                            "currency": "EUR",
                            "label": category.value,
                        },
                        ensure_ascii=False,
                    )
                )
    OUT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} labeled examples written to {OUT_PATH}")


if __name__ == "__main__":
    main()
