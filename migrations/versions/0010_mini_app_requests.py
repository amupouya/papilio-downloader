"""Give Mini App submissions their own per-user idempotency key."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | Sequence[str] | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    table = "tbl_telegram_deliveries"
    op.alter_column(
        table, "update_id", existing_type=sa.BigInteger(), nullable=True
    )
    op.add_column(
        table, sa.Column("mini_app_request_id", sa.BigInteger(), nullable=True)
    )
    op.add_column(
        table,
        sa.Column(
            "rejected", sa.Integer(), nullable=False, server_default="0"
        ),
    )
    op.create_unique_constraint(
        "uq_telegram_delivery_mini_app",
        table,
        ["bot_id", "profile_id", "mini_app_request_id"],
    )


def downgrade() -> None:
    table = "tbl_telegram_deliveries"
    op.drop_constraint("uq_telegram_delivery_mini_app", table, type_="unique")
    op.execute(
        "UPDATE tbl_telegram_deliveries "
        "SET update_id = -id WHERE update_id IS NULL"
    )
    op.drop_column(table, "rejected")
    op.drop_column(table, "mini_app_request_id")
    op.alter_column(
        table, "update_id", existing_type=sa.BigInteger(), nullable=False
    )
