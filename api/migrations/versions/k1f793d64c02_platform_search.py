"""Owner-bound immutable platform search pages and short-lived cache."""

import sqlalchemy as sa
from alembic import op

revision = "k1f793d64c02"
down_revision = "j9e682c53b01"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tbl_search_pages",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("query_key", sa.String(64), nullable=False),
        sa.Column("platform", sa.String(16), nullable=False),
        sa.Column("query", sa.String(200), nullable=False),
        sa.Column("previous_id", sa.String(36), nullable=True),
        sa.Column("results", sa.JSON(), nullable=False),
        sa.Column("continuation", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("previous_id", name="uq_search_successor"),
    )
    op.create_index(
        "ix_search_cache",
        "tbl_search_pages",
        ["owner_id", "query_key", "created_at"],
    )
    op.create_index("ix_search_expiry", "tbl_search_pages", ["expires_at"])


def downgrade():
    op.drop_table("tbl_search_pages")
