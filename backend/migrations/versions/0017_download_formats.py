"""Persist output choices and snapshot the selected format on each job."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0017"
down_revision: str | Sequence[str] | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tbl_format_preferences",
        sa.Column(
            "id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_user_profiles.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("output_format", sa.String(16), nullable=False),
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
    op.add_column(
        "tbl_download_jobs",
        sa.Column(
            "output_format",
            sa.String(16),
            nullable=False,
            server_default="original",
        ),
    )


def downgrade() -> None:
    op.drop_column("tbl_download_jobs", "output_format")
    op.drop_table("tbl_format_preferences")
