"""Store initial Telegram button appearances with the content preset."""

from alembic import op
from sqlalchemy import Column, text
from sqlalchemy.dialects.postgresql import JSONB

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "tbl_telegram_content_presets",
        Column(
            "buttons",
            JSONB(),
            nullable=False,
            server_default=text("'{}'::jsonb"),
        ),
    )


def downgrade() -> None:
    op.drop_column("tbl_telegram_content_presets", "buttons")
