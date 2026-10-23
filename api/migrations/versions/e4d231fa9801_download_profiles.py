"""Persist immutable output profile for retries, replay and cache isolation."""

import sqlalchemy as sa
from alembic import op

revision = "e4d231fa9801"
down_revision = "d3a20c8e5101"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "tbl_download_jobs",
        sa.Column(
            "profile", sa.String(8), nullable=False, server_default="auto"
        ),
    )


def downgrade():
    if (
        op.get_bind()
        .execute(
            sa.text(
                "SELECT COUNT(*) FROM tbl_download_jobs "
                "WHERE profile <> 'auto'"
            )
        )
        .scalar()
    ):
        raise RuntimeError(
            "Non-default output intents exist; preserve them before downgrade"
        )
    op.drop_column("tbl_download_jobs", "profile")
