"""Keep each user's language, video and audio preferences independently."""

import sqlalchemy as sa
from alembic import op

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None

table = "tbl_format_preferences"


def upgrade() -> None:
    op.add_column(table, sa.Column("language", sa.String(2), nullable=True))
    op.add_column(
        table,
        sa.Column(
            "mode", sa.String(8), nullable=False, server_default="original"
        ),
    )
    op.add_column(
        table,
        sa.Column(
            "video_format",
            sa.String(16),
            nullable=False,
            server_default="v720",
        ),
    )
    op.add_column(
        table,
        sa.Column(
            "audio_format",
            sa.String(16),
            nullable=False,
            server_default="audio",
        ),
    )
    op.execute(
        "UPDATE tbl_format_preferences "
        "SET mode = CASE WHEN output_format LIKE 'v%' THEN 'video' "
        "WHEN output_format = 'original' THEN 'original' ELSE 'audio' END, "
        "video_format = CASE WHEN output_format LIKE 'v%' "
        "THEN output_format ELSE 'v720' END, "
        "audio_format = CASE WHEN output_format = 'audio' "
        "OR output_format LIKE 'a%' "
        "THEN output_format ELSE 'audio' END"
    )
    op.drop_column(table, "output_format")


def downgrade() -> None:
    op.add_column(
        table,
        sa.Column(
            "output_format",
            sa.String(16),
            nullable=False,
            server_default="original",
        ),
    )
    op.execute(
        "UPDATE tbl_format_preferences SET output_format = CASE mode "
        "WHEN 'video' THEN video_format WHEN 'audio' THEN audio_format "
        "ELSE 'original' END"
    )
    op.alter_column(table, "output_format", server_default=None)
    for column in ("language", "mode", "video_format", "audio_format"):
        op.drop_column(table, column)
