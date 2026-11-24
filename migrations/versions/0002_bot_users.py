"""bot users

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-24 16:54:30.939488

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE EXTENSION IF NOT EXISTS permuteseq")
    op.execute(
        "CREATE SEQUENCE tbl_user_profiles_id_seq "
        "START WITH 1000000000 MINVALUE 1000000000 "
        "MAXVALUE 9999999999 NO CYCLE"
    )
    op.create_table(
        "tbl_user_profiles",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "id",
            sa.BigInteger(),
            server_default=sa.text(
                "permute_nextval('tbl_user_profiles_id_seq'::regclass, 0)"
            ),
            autoincrement=False,
            nullable=False,
        ),
        sa.Column("telegram_user_id", sa.BigInteger(), nullable=False),
        sa.Column("first_name", sa.String(length=255), nullable=False),
        sa.Column("last_name", sa.String(length=255), nullable=True),
        sa.Column("username", sa.String(length=255), nullable=True),
        sa.Column(
            "last_started_at", sa.DateTime(timezone=True), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("telegram_user_id"),
    )
    op.execute(
        "ALTER SEQUENCE tbl_user_profiles_id_seq OWNED BY tbl_user_profiles.id"
    )
    op.create_table(
        "tbl_user_stats",
        sa.Column("id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("profile_id", sa.BigInteger(), nullable=False),
        sa.Column("channel", sa.String(length=55), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column(
            "count", sa.BigInteger(), server_default="1", nullable=False
        ),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["profile_id"], ["tbl_user_profiles.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_tbl_user_stats_profile_id"),
        "tbl_user_stats",
        ["profile_id"],
        unique=False,
    )
    op.create_table(
        "tbl_user_totals",
        sa.Column("profile_id", sa.BigInteger(), nullable=False),
        sa.Column("download_count", sa.BigInteger(), nullable=False),
        sa.Column("download_bytes", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ["profile_id"], ["tbl_user_profiles.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("profile_id"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("tbl_user_totals")
    op.drop_index(
        op.f("ix_tbl_user_stats_profile_id"), table_name="tbl_user_stats"
    )
    op.drop_table("tbl_user_stats")
    op.drop_table("tbl_user_profiles")
