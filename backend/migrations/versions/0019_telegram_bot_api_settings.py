"""Persist the credentials for the self-hosted Telegram Bot API."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0019"
down_revision: str | Sequence[str] | None = "0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    name = "tbl_telegram_bot_api_settings"
    op.create_table(
        name,
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("api_id", sa.Integer(), nullable=False),
        sa.Column("encrypted_hash", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "uq_telegram_bot_api_settings_singleton",
        name,
        [sa.literal_column("(true)")],
        unique=True,
    )


def downgrade() -> None:
    op.drop_table("tbl_telegram_bot_api_settings")
