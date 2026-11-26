"""Create independent Telegram profile, content and button settings."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _create_table(name: str, *columns: sa.Column | sa.Constraint) -> None:
    sequence = f"{name}_id_seq"
    op.execute(
        f"CREATE SEQUENCE {sequence} START WITH 1000000000 "
        "MINVALUE 1000000000 MAXVALUE 9999999999 NO CYCLE"
    )
    op.create_table(
        name,
        sa.Column(
            "id",
            sa.BigInteger(),
            server_default=sa.text(
                f"permute_nextval('{sequence}'::regclass, 0)"
            ),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        *columns,
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(f"ALTER SEQUENCE {sequence} OWNED BY {name}.id")


def upgrade() -> None:
    _create_table(
        "tbl_telegram_bots",
        sa.Column("telegram_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("username", sa.Text(), nullable=True),
        sa.Column("owner_telegram_id", sa.BigInteger(), nullable=True),
        sa.Column("owner_premium", sa.Boolean(), nullable=True),
        sa.Column("connected", sa.Boolean(), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ciphertext", sa.Text(), nullable=False),
        sa.UniqueConstraint("telegram_id"),
    )
    op.create_index(
        "ix_telegram_bots_health", "tbl_telegram_bots", ["checked_at", "id"]
    )
    _create_table(
        "tbl_telegram_settings",
        sa.Column(
            "bot_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_bots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.UniqueConstraint("bot_id"),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("mini_app_url", sa.Text(), nullable=True),
    )
    _create_table(
        "tbl_telegram_content",
        sa.Column(
            "bot_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_bots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.UniqueConstraint("bot_id"),
        sa.Column("texts", JSONB(), nullable=False),
        sa.Column("images", JSONB(), nullable=False),
    )
    _create_table(
        "tbl_telegram_buttons",
        sa.Column(
            "bot_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_bots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("style", sa.String(length=7), nullable=True),
        sa.Column("emoji", sa.Text(), nullable=True),
        sa.Column("custom_emoji_id", sa.Text(), nullable=True),
    )
    op.create_unique_constraint(
        "uq_tbl_telegram_buttons_bot_id_key",
        "tbl_telegram_buttons",
        ["bot_id", "key"],
    )


def downgrade() -> None:
    op.drop_table("tbl_telegram_buttons")
    op.drop_table("tbl_telegram_content")
    op.drop_table("tbl_telegram_settings")
    op.drop_table("tbl_telegram_bots")
