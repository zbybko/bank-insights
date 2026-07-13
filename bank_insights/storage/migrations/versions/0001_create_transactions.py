"""create transactions table

Revision ID: 0001
Revises:
Create Date: 2026-07-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("hash", sa.String(length=64), nullable=False),
        sa.Column("external_id", sa.String(length=128), nullable=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("booking_date", sa.Date(), nullable=False),
        sa.Column("value_date", sa.Date(), nullable=True),
        # Decimal stored as canonical text — SQLite would degrade NUMERIC to float.
        sa.Column("amount", sa.Text(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("counterparty", sa.String(length=256), nullable=True),
        sa.Column("raw_description", sa.Text(), nullable=False),
        sa.Column("normalized_description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=True),
    )
    op.create_index("ix_transactions_hash", "transactions", ["hash"], unique=True)
    op.create_index("ix_transactions_source", "transactions", ["source"])
    op.create_index("ix_transactions_booking_date", "transactions", ["booking_date"])


def downgrade() -> None:
    op.drop_index("ix_transactions_booking_date", table_name="transactions")
    op.drop_index("ix_transactions_source", table_name="transactions")
    op.drop_index("ix_transactions_hash", table_name="transactions")
    op.drop_table("transactions")
