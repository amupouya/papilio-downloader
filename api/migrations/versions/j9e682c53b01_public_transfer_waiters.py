"""Public reference provenance and durable concurrent transfer waiters."""

import sqlalchemy as sa
from alembic import op

revision = "j9e682c53b01"
down_revision = "i8d571b42a90"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "tbl_delivery_works",
        sa.Column(
            "public_cache",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "tbl_download_jobs",
        sa.Column("waiting_for", sa.String(36), nullable=True),
    )
    op.create_index(
        "ix_download_waiting", "tbl_download_jobs", ["status", "waiting_for"]
    )
    op.create_index(
        "ix_download_shared",
        "tbl_download_jobs",
        ["url", "profile", "status"],
        mysql_length={"url": 191},
    )


def downgrade():
    if (
        op.get_bind()
        .execute(
            sa.text(
                "SELECT COUNT(*) FROM tbl_download_jobs "
                "WHERE status = 'waiting_transfer'"
            )
        )
        .scalar_one()
    ):
        raise RuntimeError("Recover transfer waiters before downgrade")
    op.drop_index("ix_download_shared", table_name="tbl_download_jobs")
    op.drop_index("ix_download_waiting", table_name="tbl_download_jobs")
    op.drop_column("tbl_download_jobs", "waiting_for")
    op.drop_column("tbl_delivery_works", "public_cache")
