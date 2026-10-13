"""Durable grouped outbox and fenced inbox receipts."""

import sqlalchemy as sa
from alembic import op

revision = "e43ca86125b9"
down_revision = "d104e83f295c"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tbl_outboxes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("group_name", sa.String(64), nullable=False),
        sa.Column("kind", sa.String(64), nullable=False),
        sa.Column("aggregate_id", sa.String(36), nullable=False),
        sa.Column("acknowledged", sa.Boolean(), nullable=False),
        sa.Column(
            "next_attempt_at", sa.DateTime(timezone=True), nullable=False
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "group_name", "kind", "aggregate_id", name="uq_outbox_event"
        ),
    )
    op.create_index(
        "ix_outbox_due", "tbl_outboxes", ["acknowledged", "next_attempt_at"]
    )
    op.create_table(
        "tbl_inboxes",
        sa.Column("message_id", sa.String(36), primary_key=True),
        sa.Column("group_name", sa.String(64), primary_key=True),
        sa.Column("token", sa.String(36), nullable=False),
        sa.Column("completed", sa.Boolean(), nullable=False),
        sa.Column("lease_until", sa.DateTime(timezone=True), nullable=False),
    )
    # Preserve pre-release durable work; Redis may still contain its job IDs.
    jobs = sa.table(
        "tbl_download_jobs",
        sa.column("id"),
        sa.column("status"),
        sa.column("created_at"),
    )
    messages = sa.table(
        "tbl_outboxes",
        *[
            sa.column(name)
            for name in [
                "id",
                "group_name",
                "kind",
                "aggregate_id",
                "acknowledged",
                "next_attempt_at",
                "created_at",
            ]
        ],
    )
    op.execute(
        sa.insert(messages).from_select(
            [
                "id",
                "group_name",
                "kind",
                "aggregate_id",
                "acknowledged",
                "next_attempt_at",
                "created_at",
            ],
            sa.select(
                jobs.c.id,
                sa.literal("downloads.transfer.v1"),
                sa.literal("download.requested.v1"),
                jobs.c.id,
                sa.literal(False),
                sa.func.utc_timestamp(),
                jobs.c.created_at,
            ).where(
                jobs.c.status.in_(["queued", "downloading", "delivering"])
            ),
        )
    )


def downgrade():
    op.drop_table("tbl_inboxes")
    op.drop_index("ix_outbox_due", table_name="tbl_outboxes")
    op.drop_table("tbl_outboxes")
