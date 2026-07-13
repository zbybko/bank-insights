"""Minimal CLI for phase 1: run migrations and import CSV exports.

Usage:
    python -m bank_insights.cli import-csv --source revolut demo_data/revolut_demo.csv
    python -m bank_insights.cli import-csv --source sparkasse demo_data/sparkasse_demo.csv

argparse is Python's stdlib answer to commander/yargs — no dependency needed for
a couple of subcommands.
"""

import argparse
import os
import sys
from pathlib import Path

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from dotenv import load_dotenv

from bank_insights.connectors import parse_revolut_csv, parse_sparkasse_csv
from bank_insights.storage import TransactionRepository, create_session_factory, get_engine

_PARSERS = {
    "revolut": parse_revolut_csv,
    "sparkasse": parse_sparkasse_csv,
}

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _db_path() -> Path:
    load_dotenv()
    return Path(os.environ.get("BANK_INSIGHTS_DB_PATH", "data/bank_insights.db"))


def _migrate(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    config = AlembicConfig(_PROJECT_ROOT / "alembic.ini")
    config.set_main_option(
        "script_location", str(_PROJECT_ROOT / "bank_insights/storage/migrations")
    )
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    alembic_command.upgrade(config, "head")


def _import_csv(source: str, csv_path: Path) -> int:
    if not csv_path.exists():
        print(f"error: file not found: {csv_path}", file=sys.stderr)
        return 1
    transactions = _PARSERS[source](csv_path)
    db_path = _db_path()
    _migrate(db_path)
    engine = get_engine(db_path)
    with create_session_factory(engine)() as session:
        result = TransactionRepository(session).import_batch(transactions)
    print(
        f"{source}: parsed {len(transactions)}, inserted {result.inserted}, "
        f"already present {result.skipped_existing} (db: {db_path})"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bank-insights")
    subparsers = parser.add_subparsers(dest="command", required=True)

    import_parser = subparsers.add_parser("import-csv", help="import a bank CSV export")
    import_parser.add_argument("--source", choices=sorted(_PARSERS), required=True)
    import_parser.add_argument("csv_path", type=Path)

    args = parser.parse_args(argv)
    if args.command == "import-csv":
        return _import_csv(args.source, args.csv_path)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
