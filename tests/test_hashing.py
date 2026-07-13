from datetime import date
from decimal import Decimal

from bank_insights.core.hashing import TransactionDraft, compute_hash, finalize_batch
from bank_insights.core.models import Source


def _draft(**overrides: object) -> TransactionDraft:
    defaults: dict[str, object] = {
        "source": Source.REVOLUT,
        "booking_date": date(2026, 7, 1),
        "amount": Decimal("-4.50"),
        "currency": "EUR",
        "counterparty": "Cafe Sonnenschein",
        "raw_description": "Cafe Sonnenschein",
    }
    return TransactionDraft(**{**defaults, **overrides})


def test_hash_is_deterministic() -> None:
    assert compute_hash(_draft()) == compute_hash(_draft())


def test_external_id_wins_over_fingerprint() -> None:
    a = _draft(external_id="tx-1", raw_description="one thing")
    b = _draft(external_id="tx-1", raw_description="different thing")
    assert compute_hash(a) == compute_hash(b)


def test_amount_representation_does_not_change_hash() -> None:
    # Decimal("4.5") == Decimal("4.50") — their hashes must match too.
    assert compute_hash(_draft(amount=Decimal("-4.5"))) == compute_hash(
        _draft(amount=Decimal("-4.50"))
    )


def test_identical_rows_in_one_batch_get_distinct_stable_hashes() -> None:
    # Two identical coffees on the same day are two real transactions.
    batch1 = finalize_batch([_draft(), _draft()])
    assert batch1[0].hash != batch1[1].hash
    # ...and re-parsing the same file reproduces the same pair of hashes.
    batch2 = finalize_batch([_draft(), _draft()])
    assert [tx.hash for tx in batch1] == [tx.hash for tx in batch2]


def test_different_transactions_get_different_hashes() -> None:
    assert compute_hash(_draft()) != compute_hash(_draft(amount=Decimal("-5.00")))
