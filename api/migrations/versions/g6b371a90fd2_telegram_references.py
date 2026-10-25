"""Confirmed, scoped Telegram file references for fast replay."""

import sqlalchemy as sa
from alembic import op

revision = "g6b371a90fd2"
down_revision = "f5b023a1c701"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tbl_telegram_files",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("job_id", sa.String(36), nullable=False),
        sa.Column("item_index", sa.Integer(), nullable=False),
        sa.Column("total_items", sa.Integer(), nullable=False),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("bot_id", sa.BigInteger(), nullable=False),
        sa.Column("origin_key", sa.String(64), nullable=False),
        sa.Column("profile", sa.String(8), nullable=False),
        sa.Column("file_id", sa.String(512), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("filename", sa.String(120), nullable=False),
        sa.Column("bytes", sa.BigInteger(), nullable=False),
        sa.Column("public", sa.Boolean(), nullable=False),
        sa.Column("valid", sa.Boolean(), nullable=False),
        sa.Column("media", sa.JSON(), nullable=True),
        sa.Column("source_url", sa.String(2048), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["job_id"], ["tbl_download_jobs.id"], ondelete="CASCADE"
        ),
    )
    op.create_index(
        "ix_telegram_file_lookup",
        "tbl_telegram_files",
        ["origin_key", "profile", "bot_id", "created_at"],
    )


def downgrade():
    op.drop_index("ix_telegram_file_lookup", table_name="tbl_telegram_files")
    op.drop_table("tbl_telegram_files")
