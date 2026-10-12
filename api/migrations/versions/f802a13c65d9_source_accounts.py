"""Encrypted, versioned source sessions with durable verification leases."""

import sqlalchemy as sa
from alembic import op

revision = "f802a13c65d9"
down_revision = "c701e8219a40"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tbl_source_accounts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("provider", sa.String(24), nullable=False),
        sa.Column("alias", sa.String(80), nullable=False),
        sa.Column("encrypted_cookies", sa.JSON(), nullable=False),
        sa.Column("encryption_key_id", sa.String(64), nullable=False),
        sa.Column("version", sa.BigInteger(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("last_verified_at", sa.DateTime(), nullable=True),
        sa.Column("last_checked_at", sa.DateTime(), nullable=True),
        sa.Column("last_transfer_at", sa.DateTime(), nullable=True),
        sa.Column("last_error", sa.String(64), nullable=True),
        sa.Column("next_check_at", sa.DateTime(), nullable=False),
        sa.Column("check_token", sa.String(36), nullable=True),
        sa.Column("check_lease_until", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("provider", "alias", name="uq_source_account"),
    )
    op.create_index("ix_source_account_check", "tbl_source_accounts", ["status", "next_check_at"])


def downgrade():
    op.drop_table("tbl_source_accounts")
