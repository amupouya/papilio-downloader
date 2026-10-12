"""Independent ordered collection receipts and durable sent count."""

import sqlalchemy as sa
from alembic import op

revision = "a24d716ef890"
down_revision = "f802a13c65d9"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "tbl_download_jobs",
        sa.Column(
            "sent_items", sa.Integer(), nullable=False, server_default="0"
        ),
    )
    op.create_table(
        "tbl_delivery_items",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("job_id", sa.String(36), nullable=False),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("artifact_token", sa.String(36), nullable=False),
        sa.Column("item_index", sa.Integer(), nullable=False),
        sa.Column("total_items", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(120), nullable=False),
        sa.Column("bytes", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("receipt", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["job_id"], ["tbl_download_jobs.id"], name="fk_delivery_item_job"
        ),
        sa.UniqueConstraint("job_id", "item_index", name="uq_delivery_item"),
        sa.UniqueConstraint("owner_id", "receipt", name="uq_delivery_receipt"),
    )


def downgrade():
    op.drop_table("tbl_delivery_items")
    op.drop_column("tbl_download_jobs", "sent_items")
