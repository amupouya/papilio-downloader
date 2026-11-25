"""Record owned download jobs and their ordered outcomes."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "CREATE SEQUENCE tbl_download_jobs_id_seq "
        "START WITH 1000000000 MINVALUE 1000000000 "
        "MAXVALUE 9999999999 NO CYCLE"
    )
    op.create_table(
        "tbl_download_jobs",
        sa.Column(
            "id",
            sa.BigInteger(),
            server_default=sa.text(
                "permute_nextval('tbl_download_jobs_id_seq'::regclass, 0)"
            ),
            nullable=False,
        ),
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
        sa.Column("profile_id", sa.BigInteger(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("items", JSONB(none_as_null=True), nullable=True),
        sa.Column("failure", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["profile_id"], ["tbl_user_profiles.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_tbl_download_jobs_profile_id", "tbl_download_jobs", ["profile_id"]
    )
    op.execute(
        "ALTER SEQUENCE tbl_download_jobs_id_seq OWNED BY tbl_download_jobs.id"
    )


def downgrade() -> None:
    op.drop_table("tbl_download_jobs")
