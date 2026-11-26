"""Store bot promotions, current memberships and membership transitions."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | Sequence[str] | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _create_table(name: str, *columns: sa.Column | sa.Constraint) -> None:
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
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        *columns,
    )
    op.execute(f"ALTER SEQUENCE {sequence} OWNED BY {name}.id")


def _membership_columns(*, require_update: bool) -> list[sa.Column]:
    return [
        sa.Column(
            "promotion_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_promotions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("telegram_user_id", sa.BigInteger(), nullable=False),
        sa.Column("is_member", sa.Boolean(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("update_id", sa.BigInteger(), nullable=not require_update),
    ]


def upgrade() -> None:
    _create_table(
        "tbl_telegram_promotions",
        sa.Column(
            "bot_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_telegram_bots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("username", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("banner_url", sa.Text(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("active_since", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "bot_id", "chat_id", name="uq_telegram_promotion_channel"
        ),
    )
    op.create_index(
        "ix_telegram_promotions_active",
        "tbl_telegram_promotions",
        ["bot_id", "active", "id"],
    )
    _create_table(
        "tbl_telegram_memberships",
        *_membership_columns(require_update=False),
        sa.UniqueConstraint(
            "promotion_id",
            "telegram_user_id",
            name="uq_telegram_membership_user",
        ),
    )
    _create_table(
        "tbl_telegram_membership_events",
        *_membership_columns(require_update=True),
        sa.UniqueConstraint(
            "promotion_id",
            "observed_at",
            "update_id",
            name="uq_telegram_membership_event",
        ),
    )
    op.create_index(
        "ix_telegram_membership_events_user",
        "tbl_telegram_membership_events",
        ["promotion_id", "telegram_user_id", "observed_at", "update_id"],
    )


def downgrade() -> None:
    op.drop_table("tbl_telegram_membership_events")
    op.drop_table("tbl_telegram_memberships")
    op.drop_table("tbl_telegram_promotions")
