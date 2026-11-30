"""Keep the language of a Telegram request for its asynchronous replies."""

from alembic import op
from sqlalchemy import Column, String

revision = "0024"
down_revision = "0023"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "tbl_telegram_deliveries",
        Column(
            "locale", String(length=2), nullable=False, server_default="fa"
        ),
    )


def downgrade() -> None:
    op.drop_column("tbl_telegram_deliveries", "locale")
