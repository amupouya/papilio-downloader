"""Durable voluntary Stars orders and payment support requests."""

import sqlalchemy as sa
from alembic import op

revision = "d104e83f295c"
down_revision = "a903d72e184b"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tbl_tip_guards",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("offset", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "tbl_tips",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("request_key", sa.String(100), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("terms", sa.String(32), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("checkout_id", sa.String(128), nullable=True),
        sa.Column("charge_id", sa.String(255), nullable=True),
        sa.Column("refunded", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("owner_id", "request_key", name="uq_tip_request"),
        sa.UniqueConstraint("charge_id", name="uq_tip_charge"),
        sa.CheckConstraint(
            "amount >= 1 AND amount <= 10000", name="ck_tip_amount"
        ),
    )
    op.create_table(
        "tbl_tip_refunds",
        sa.Column("charge_id", sa.String(255), primary_key=True),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
    )
    op.create_table(
        "tbl_payment_supports",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("text", sa.String(2000), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade():
    op.drop_table("tbl_payment_supports")
    op.drop_table("tbl_tip_refunds")
    op.drop_table("tbl_tips")
    op.drop_table("tbl_tip_guards")
