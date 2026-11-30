"""Allow per-bot timed deletion of delivered PH messages."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0021"
down_revision: str | Sequence[str] | None = "0020"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tbl_telegram_settings",
        sa.Column("ph_delete_after_seconds", sa.Integer(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("tbl_telegram_settings", "ph_delete_after_seconds")
