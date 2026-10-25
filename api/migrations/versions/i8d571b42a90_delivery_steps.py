"""Independent immutable delivery steps and indexed preparation attempts."""

import sqlalchemy as sa
from alembic import op

revision = "i8d571b42a90"
down_revision = "h7c261a93e01"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "ix_download_prepare_event",
        "tbl_download_jobs",
        ["prepare_event_id"],
        unique=True,
    )
    op.create_table(
        "tbl_delivery_steps",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("work_id", sa.String(36), nullable=False),
        sa.Column("cursor", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["work_id"], ["tbl_delivery_works.id"], ondelete="CASCADE"
        ),
        sa.UniqueConstraint("work_id", "cursor", name="uq_delivery_step"),
    )


def downgrade():
    if (
        op.get_bind()
        .execute(sa.text("SELECT COUNT(*) FROM tbl_delivery_steps"))
        .scalar_one()
    ):
        raise RuntimeError("Retain delivery evidence on rollback")
    op.drop_table("tbl_delivery_steps")
    op.drop_index("ix_download_prepare_event", table_name="tbl_download_jobs")
