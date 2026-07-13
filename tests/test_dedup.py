"""End-to-end proof of CLAUDE.md rule 1: re-importing never duplicates rows."""

from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from bank_insights.connectors import parse_revolut_csv, parse_sparkasse_csv
from bank_insights.storage import TransactionRepository, create_session_factory, get_engine
from bank_insights.storage.orm import Base


@pytest.fixture
def session(tmp_path: Path) -> Session:
    engine = get_engine(tmp_path / "test.db")
    # Tests build the schema straight from the ORM metadata; the real CLI goes
    # through Alembic. Both describe the same table (guarded by test_migration).
    Base.metadata.create_all(engine)
    return create_session_factory(engine)()


def test_reimport_is_idempotent(revolut_csv: Path, session: Session) -> None:
    repo = TransactionRepository(session)
    txs = parse_revolut_csv(revolut_csv)

    first = repo.import_batch(txs)
    assert first.inserted == len(txs)

    second = repo.import_batch(parse_revolut_csv(revolut_csv))
    assert second.inserted == 0
    assert second.skipped_existing == len(txs)
    assert repo.count() == len(txs)


def test_extended_export_adds_only_new_rows(revolut_csv: Path, session: Session) -> None:
    """Simulates the real workflow: next month's export contains last month too."""
    repo = TransactionRepository(session)
    txs = parse_revolut_csv(revolut_csv)

    repo.import_batch(txs[:2])  # older, shorter export
    result = repo.import_batch(txs)  # newer export: same rows + more
    assert result.inserted == len(txs) - 2
    assert repo.count() == len(txs)


def test_sources_do_not_collide(revolut_csv: Path, sparkasse_csv: Path, session: Session) -> None:
    repo = TransactionRepository(session)
    revolut = parse_revolut_csv(revolut_csv)
    sparkasse = parse_sparkasse_csv(sparkasse_csv)

    repo.import_batch(revolut)
    repo.import_batch(sparkasse)
    assert repo.count() == len(revolut) + len(sparkasse)


def test_roundtrip_preserves_decimal_amounts(revolut_csv: Path, session: Session) -> None:
    repo = TransactionRepository(session)
    original = parse_revolut_csv(revolut_csv)
    repo.import_batch(original)

    stored = repo.all_transactions()
    assert sorted(tx.amount for tx in stored) == sorted(tx.amount for tx in original)
    # Decimal survived the TEXT column round-trip — no float crept in.
    assert all(type(tx.amount).__name__ == "Decimal" for tx in stored)
