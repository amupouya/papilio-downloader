"""Durable manifests make object-store cleanup idempotent after crashes."""

import sqlalchemy as sa
from alembic import op

revision = "8c4e2a91b730"
down_revision = "f326a0514b7e"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tbl_archive_manifests",
        sa.Column("token", sa.String(36), primary_key=True),
        sa.Column("job_id", sa.String(36), nullable=False),
        sa.Column("objects", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_tbl_archive_manifests_job_id",
        "tbl_archive_manifests",
        ["job_id"],
    )


def downgrade():
    op.drop_index(
        "ix_tbl_archive_manifests_job_id",
        table_name="tbl_archive_manifests",
    )
    op.drop_table("tbl_archive_manifests")
