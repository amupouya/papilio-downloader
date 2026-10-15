"""Index owner-scoped successful media lookup."""

from alembic import op

revision = "9d5f3b02c841"
down_revision = "8c4e2a91b730"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "ix_job_cache",
        "tbl_download_jobs",
        ["owner_id", "status", "url", "created_at"],
        mysql_length={"url": 191},
    )


def downgrade():
    op.drop_index("ix_job_cache", table_name="tbl_download_jobs")
