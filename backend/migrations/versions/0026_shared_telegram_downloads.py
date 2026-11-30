"""Persist chat installations and the destination of shared deliveries."""

import sqlalchemy as sa
from alembic import op

revision = "0026"
down_revision = "0025"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("tbl_user_profiles", "last_started_at", nullable=True)
    op.create_table(
        "tbl_telegram_chat_installations",
        sa.Column(
            "bot_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_bots.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("chat_id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "profile_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_user_profiles.id", ondelete="SET NULL"),
        ),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("update_id", sa.BigInteger(), nullable=False),
    )
    for name in ("chat_id", "thread_id", "reply_to_message_id"):
        op.add_column(
            "tbl_telegram_deliveries", sa.Column(name, sa.BigInteger())
        )
    op.add_column(
        "tbl_telegram_deliveries",
        sa.Column(
            "credit_user",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )


def downgrade() -> None:
    for name in ("credit_user", "reply_to_message_id", "thread_id", "chat_id"):
        op.drop_column("tbl_telegram_deliveries", name)
    op.drop_table("tbl_telegram_chat_installations")
    op.execute(
        "UPDATE tbl_user_profiles SET last_started_at = created_at "
        "WHERE last_started_at IS NULL"
    )
    op.alter_column("tbl_user_profiles", "last_started_at", nullable=False)
