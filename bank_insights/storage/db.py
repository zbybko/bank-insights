"""Engine and session wiring."""

from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def get_engine(db_path: Path) -> Engine:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(f"sqlite:///{db_path}")


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    # sessionmaker is a factory for DB sessions (units of work) — closer to
    # "one Prisma client per request scope" than to a global connection.
    return sessionmaker(bind=engine, expire_on_commit=False)
