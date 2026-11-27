"""Own uploaded content images by their Telegram bot."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | Sequence[str] | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    table = "tbl_telegram_images"
    op.create_table(
        table,
        sa.Column(
            "file_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_files.id", ondelete="CASCADE"),
            primary_key=True,
            autoincrement=False,
        ),
        sa.Column(
            "bot_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_bots.id", ondelete="CASCADE"),
            nullable=False,
        ),
    )
    op.create_index("ix_tbl_telegram_images_bot_id", table, ["bot_id"])


def downgrade() -> None:
    op.drop_table("tbl_telegram_images")
