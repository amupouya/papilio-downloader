"""Store appearance independently for each Telegram Mini App."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: str | Sequence[str] | None = "0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tbl_telegram_mini_app_appearances",
        sa.Column(
            "id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_bots.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("template", sa.String(16), nullable=False),
        sa.Column("brand_name", sa.String()),
        sa.Column("tagline", sa.String()),
        sa.Column("accent", sa.String()),
        sa.Column("light_background", sa.String()),
        sa.Column("dark_background", sa.String()),
        sa.Column(
            "logo_file_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_images.file_id", ondelete="SET NULL"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )


def downgrade() -> None:
    op.drop_table("tbl_telegram_mini_app_appearances")
