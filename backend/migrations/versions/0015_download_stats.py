"""Record technical outcome measurements for newly finished downloads."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: str | Sequence[str] | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    table = "tbl_download_stats"
    op.create_table(
        table,
        sa.Column(
            "download_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_download_jobs.id", ondelete="CASCADE"),
            autoincrement=False,
            primary_key=True,
        ),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("channel", sa.String(55), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("stored_files", sa.BigInteger(), nullable=False),
        sa.Column("stored_bytes", sa.BigInteger(), nullable=False),
    )
    op.create_index("ix_download_stats_time", table, ["observed_at"])
    op.create_index(
        "ix_download_stats_channel_time", table, ["channel", "observed_at"]
    )

    for bucket in ("day", "hour"):
        op.execute(
            f"CREATE STATISTICS download_stats_{bucket}_ndistinct (ndistinct) "
            f"ON date_bin(INTERVAL '1 {bucket}', observed_at, "
            "TIMESTAMPTZ '1970-01-01 00:00:00+00'), channel "
            "FROM tbl_download_stats"
        )


def downgrade() -> None:
    op.drop_table("tbl_download_stats")
