"""Store Telegram bot registration attempts and their final status."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | Sequence[str] | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    table = "tbl_bot_registrations"
    sequence = f"{table}_id_seq"
    op.execute(
        f"CREATE SEQUENCE {sequence} START WITH 1000000000 "
        "MINVALUE 1000000000 MAXVALUE 9999999999 NO CYCLE"
    )
    op.create_table(
        table,
        sa.Column(
            "id",
            sa.BigInteger(),
            nullable=False,
            server_default=sa.text(
                f"permute_nextval('{sequence}'::regclass, 0)"
            ),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column("status", sa.String(length=9), nullable=False),
        sa.Column("ciphertext", sa.Text(), nullable=True),
        sa.Column("owner_telegram_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "bot_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_bots.id"),
            nullable=True,
        ),
        sa.Column("error_code", sa.String(length=32), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(f"ALTER SEQUENCE {sequence} OWNED BY {table}.id")


def downgrade() -> None:
    op.drop_table("tbl_bot_registrations")
