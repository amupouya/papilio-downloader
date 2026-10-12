"""Retain alternative-source provenance through delivery and recovery."""

import sqlalchemy as sa
from alembic import op

revision = "c701e8219a40"
down_revision = "9d41c7f803ab"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "tbl_download_jobs", sa.Column("source_url", sa.String(2048), nullable=True)
    )


def downgrade():
    op.drop_column("tbl_download_jobs", "source_url")
