"""Optional channel invitations and weekly support reminders."""

import sqlalchemy as sa
from alembic import op

revision = "f5b023a1c701"
down_revision = "e4d231fa9801"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tbl_audiences",
        sa.Column("owner_id", sa.BigInteger(), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("blocked", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "tbl_reminder_campaigns",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("channel", sa.String(40), nullable=False),
        sa.Column("ceiling", sa.BigInteger(), nullable=False),
        sa.Column("cursor", sa.BigInteger(), nullable=False),
        sa.Column("batch", sa.Integer(), nullable=False),
        sa.Column("planned", sa.Boolean(), nullable=False),
        sa.Column("next_batch_at", sa.DateTime(), nullable=False),
        sa.Column("deadline", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("kind", "day"),
    )
    op.create_table(
        "tbl_reminder_deliveries",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("campaign_id", sa.String(32), nullable=False),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("channel", sa.String(40), nullable=False),
        sa.Column("batch", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("due_at", sa.DateTime(), nullable=False),
        sa.Column("deadline", sa.DateTime(), nullable=False),
        sa.Column("token", sa.String(36), nullable=True),
        sa.Column("lease_until", sa.DateTime(), nullable=True),
        sa.Column("receipt", sa.BigInteger(), nullable=True),
        sa.UniqueConstraint("campaign_id", "owner_id"),
        sa.ForeignKeyConstraint(
            ["campaign_id"], ["tbl_reminder_campaigns.id"]
        ),
        sa.ForeignKeyConstraint(["owner_id"], ["tbl_audiences.owner_id"]),
    )
    op.create_index(
        "ix_reminder_due", "tbl_reminder_deliveries", ["status", "due_at"]
    )
    op.execute(
        sa.text("""
        INSERT INTO tbl_audiences (owner_id, enabled, blocked)
        SELECT owner_id, TRUE, FALSE FROM (
            SELECT owner_id FROM tbl_subscribers
            UNION SELECT owner_id FROM tbl_download_jobs
            UNION SELECT owner_id FROM tbl_user_preferences
            UNION SELECT owner_id FROM tbl_playlists
            UNION SELECT owner_id FROM tbl_recognitions
            UNION SELECT owner_id FROM tbl_tips
        ) previous WHERE owner_id > 0
    """)
    )


def downgrade():
    if (
        op.get_bind()
        .execute(sa.text("SELECT COUNT(*) FROM tbl_reminder_deliveries"))
        .scalar_one()
    ):
        raise RuntimeError(
            "Reminder evidence exists; preserve it before downgrade"
        )
    op.drop_index("ix_reminder_due", table_name="tbl_reminder_deliveries")
    op.drop_table("tbl_reminder_deliveries")
    op.drop_table("tbl_reminder_campaigns")
    op.drop_table("tbl_audiences")
