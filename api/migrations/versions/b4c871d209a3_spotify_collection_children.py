"""Durable Spotify collection membership."""

import sqlalchemy as sa
from alembic import op

revision = "b4c871d209a3"
down_revision = "9d5f3b02c841"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "tbl_quota_reservations",
        sa.Column(
            "exempt", sa.Boolean(), nullable=False, server_default=sa.text("0")
        ),
    )
    op.add_column(
        "tbl_download_jobs",
        sa.Column("parent_id", sa.String(36), nullable=True),
    )
    op.add_column(
        "tbl_download_jobs",
        sa.Column("parent_position", sa.Integer(), nullable=True),
    )
    op.create_index(
        "ix_job_parent",
        "tbl_download_jobs",
        ["parent_id", "parent_position"],
        unique=True,
    )


def downgrade():
    op.drop_column("tbl_quota_reservations", "exempt")
    op.drop_index("ix_job_parent", table_name="tbl_download_jobs")
    op.drop_column("tbl_download_jobs", "parent_id")
    op.drop_column("tbl_download_jobs", "parent_position")
