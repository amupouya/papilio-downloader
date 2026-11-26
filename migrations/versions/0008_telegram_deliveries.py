"""Track Telegram updates and their ordered delivery requests."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    name = "tbl_telegram_deliveries"
    sequence = f"{name}_id_seq"
    op.execute(
        f"CREATE SEQUENCE {sequence} START WITH 1000000000 "
        "MINVALUE 1000000000 MAXVALUE 9999999999 NO CYCLE"
    )
    op.create_table(
        name,
        sa.Column(
            "id",
            sa.BigInteger(),
            primary_key=True,
            server_default=sa.text(
                f"permute_nextval('{sequence}'::regclass, 0)"
            ),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "bot_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_bots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "profile_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_user_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("update_id", sa.BigInteger(), nullable=False),
        sa.Column("job_ids", JSONB(), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "bot_id", "update_id", name="uq_telegram_delivery_update"
        ),
    )
    op.create_index(
        "ix_telegram_delivery_due", name, ["status", "due_at", "id"]
    )
    op.execute(f"ALTER SEQUENCE {sequence} OWNED BY {name}.id")


def downgrade() -> None:
    op.drop_table("tbl_telegram_deliveries")
