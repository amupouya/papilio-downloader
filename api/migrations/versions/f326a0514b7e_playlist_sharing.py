"""Revocable playlist bearer grants; contributor permission is independent."""

import sqlalchemy as sa
from alembic import op

revision = "f326a0514b7e"
down_revision = "e215f9403a6d"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tbl_playlist_shares",
        sa.Column("playlist_id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("token", sa.String(32), nullable=False),
        sa.Column("allow_add", sa.Boolean(), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("token", name="uq_playlist_share_token"),
    )


def downgrade():
    op.drop_table("tbl_playlist_shares")
