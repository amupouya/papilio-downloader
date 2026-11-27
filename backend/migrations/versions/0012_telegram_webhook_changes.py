"""Store asynchronous Telegram webhook changes."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0012"
down_revision: str | Sequence[str] | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    table = "tbl_telegram_webhook_changes"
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
        sa.Column(
            "bot_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_bots.id"),
            nullable=False,
        ),
        sa.Column("status", sa.String(length=11), nullable=False),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("allowed_updates", JSONB(), nullable=False),
        sa.Column("secret_ciphertext", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(f"ALTER SEQUENCE {sequence} OWNED BY {table}.id")
    op.create_index(
        "uq_telegram_webhook_change_active",
        table,
        ["bot_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('queued', 'running')"),
    )


def downgrade() -> None:
    op.drop_table("tbl_telegram_webhook_changes")
