"""Index download jobs by state and claim age."""

from collections.abc import Sequence

from alembic import op

revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_tbl_download_jobs_recovery",
        "tbl_download_jobs",
        ["status", "updated_at", "id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_tbl_download_jobs_recovery", table_name="tbl_download_jobs"
    )
