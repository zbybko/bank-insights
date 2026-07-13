"""Guard against schema drift: the Alembic migration and the ORM metadata must
describe the same table. Without this, tests (which build schema from the ORM)
could pass while the real migrated database differs.
"""

from pathlib import Path

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from sqlalchemy import create_engine, inspect

from bank_insights.storage.orm import Base

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_migration_matches_orm_metadata(tmp_path: Path) -> None:
    db_path = tmp_path / "migrated.db"
    config = AlembicConfig(PROJECT_ROOT / "alembic.ini")
    config.set_main_option(
        "script_location", str(PROJECT_ROOT / "bank_insights/storage/migrations")
    )
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    alembic_command.upgrade(config, "head")

    inspector = inspect(create_engine(f"sqlite:///{db_path}"))
    migrated_columns = {col["name"] for col in inspector.get_columns("transactions")}
    orm_columns = set(Base.metadata.tables["transactions"].columns.keys())
    assert migrated_columns == orm_columns

    unique_indexes = [ix for ix in inspector.get_indexes("transactions") if ix["unique"]]
    assert any(ix["column_names"] == ["hash"] for ix in unique_indexes)
