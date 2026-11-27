"""Store asynchronous Telegram emoji changes."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | Sequence[str] | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    table = "tbl_telegram_emoji_changes"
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
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("kind", sa.String(length=12), nullable=True),
        sa.Column("image", sa.LargeBinary(), nullable=True),
        sa.Column("filename", sa.Text(), nullable=False),
        sa.Column("fallback", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(f"ALTER SEQUENCE {sequence} OWNED BY {table}.id")
    op.create_index(
        "uq_telegram_emoji_change_active",
        table,
        ["bot_id", "name"],
        unique=True,
        postgresql_where=sa.text("status IN ('queued', 'running')"),
    )


def downgrade() -> None:
    op.drop_table("tbl_telegram_emoji_changes")
