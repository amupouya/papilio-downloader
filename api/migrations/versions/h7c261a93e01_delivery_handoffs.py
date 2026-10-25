"""Durable prepare/deliver handoffs with legacy job compatibility."""

import sqlalchemy as sa
from alembic import op

revision = "h7c261a93e01"
down_revision = "g6b371a90fd2"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "tbl_download_jobs",
        sa.Column(
            "pipeline", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
    )
    op.add_column(
        "tbl_download_jobs",
        sa.Column(
            "telegram_ready",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "tbl_download_jobs",
        sa.Column("prepare_event_id", sa.String(36), nullable=True),
    )
    op.add_column(
        "tbl_download_jobs",
        sa.Column("collection_kind", sa.String(8), nullable=True),
    )
    op.create_table(
        "tbl_delivery_works",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("job_id", sa.String(36), nullable=False),
        sa.Column("artifact_token", sa.String(36), nullable=False),
        sa.Column("item_count", sa.Integer(), nullable=False),
        sa.Column("cursor", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("references", sa.JSON(), nullable=True),
        sa.Column("attempt_token", sa.String(36), nullable=True),
        sa.Column("lease_until", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["job_id"], ["tbl_download_jobs.id"], ondelete="CASCADE"
        ),
        sa.UniqueConstraint(
            "job_id", "artifact_token", name="uq_delivery_work_attempt"
        ),
    )
    op.create_index(
        "ix_delivery_work_lease",
        "tbl_delivery_works",
        ["status", "lease_until"],
    )


def downgrade():
    connection = op.get_bind()
    if connection.execute(
        sa.text("SELECT COUNT(*) FROM tbl_delivery_works")
    ).scalar_one():
        raise RuntimeError(
            "Delivery handoffs exist; retain their evidence on rollback"
        )
    op.drop_index("ix_delivery_work_lease", table_name="tbl_delivery_works")
    op.drop_table("tbl_delivery_works")
    for name in [
        "collection_kind",
        "prepare_event_id",
        "telegram_ready",
        "pipeline",
    ]:
        op.drop_column("tbl_download_jobs", name)
