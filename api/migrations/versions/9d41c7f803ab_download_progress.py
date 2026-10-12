"""Durable collection progress and Telegram status message identity."""

import sqlalchemy as sa
from alembic import op

revision = "9d41c7f803ab"
down_revision = "7bffa9ce65bd"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "tbl_download_jobs",
        sa.Column("status_message_id", sa.BigInteger(), nullable=True),
    )
    op.add_column(
        "tbl_download_jobs",
        sa.Column("progress_percent", sa.Integer(), nullable=True),
    )
    op.add_column(
        "tbl_download_jobs",
        sa.Column("progress_basis", sa.String(8), nullable=True),
    )
    op.add_column(
        "tbl_download_jobs",
        sa.Column(
            "completed_items", sa.Integer(), nullable=False, server_default="0"
        ),
    )
    op.add_column(
        "tbl_download_jobs",
        sa.Column("total_items", sa.Integer(), nullable=True),
    )


def downgrade():
    op.drop_column("tbl_download_jobs", "total_items")
    op.drop_column("tbl_download_jobs", "completed_items")
    op.drop_column("tbl_download_jobs", "progress_basis")
    op.drop_column("tbl_download_jobs", "progress_percent")
    op.drop_column("tbl_download_jobs", "status_message_id")
