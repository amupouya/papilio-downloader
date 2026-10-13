"""Personal playlist aggregates, immutable job snapshots and receipt origins."""

import sqlalchemy as sa
from alembic import op

revision = "a903d72e184b"
down_revision = "b731d24e906a"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tbl_playlist_guards", sa.Column("id", sa.Integer(), primary_key=True)
    )
    op.create_table(
        "tbl_playlists",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("request_key", sa.String(100), nullable=False),
        sa.Column("title", sa.String(80), nullable=False),
        sa.Column("creation_title", sa.String(80), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("urls", sa.JSON(), nullable=False),
        sa.Column("deleted", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "owner_id", "request_key", name="uq_playlist_request"
        ),
    )
    op.create_index(
        "ix_playlist_owner", "tbl_playlists", ["owner_id", "deleted"]
    )
    op.add_column(
        "tbl_download_jobs", sa.Column("playlist", sa.JSON(), nullable=True)
    )
    op.add_column(
        "tbl_delivery_items",
        sa.Column("origin_url", sa.String(2048), nullable=True),
    )


def downgrade():
    op.drop_column("tbl_delivery_items", "origin_url")
    op.drop_column("tbl_download_jobs", "playlist")
    op.drop_table("tbl_playlists")
    op.drop_table("tbl_playlist_guards")
