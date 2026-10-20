"""Durable music recognition requests and idempotency."""

import sqlalchemy as sa
from alembic import op

revision = "d3a20c8e5101"
down_revision = "c9d210ae7440"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tbl_recognitions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("request_key", sa.String(100), nullable=False),
        sa.Column("status_message_id", sa.BigInteger(), nullable=True),
        sa.Column("input_value", sa.String(2048), nullable=False),
        sa.Column("input_kind", sa.String(12), nullable=False),
        sa.Column("input_digest", sa.String(64), nullable=True),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("token", sa.String(36), nullable=True),
        sa.Column("track", sa.JSON(none_as_null=True), nullable=True),
        sa.Column("matches", sa.JSON(), nullable=False),
        sa.Column("error", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "owner_id", "request_key", name="uq_recognition_request"
        ),
    )
    op.create_index(
        "ix_recognition_owner_status",
        "tbl_recognitions",
        ["owner_id", "status"],
    )


def downgrade():
    op.drop_table("tbl_recognitions")
