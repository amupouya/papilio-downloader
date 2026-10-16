"""Public media metadata and presentation support."""

import sqlalchemy as sa
from alembic import op

revision = "c9d210ae7440"
down_revision = "b4c871d209a3"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("tbl_download_jobs", "tbl_delivery_items"):
        op.add_column(
            table,
            sa.Column("media", sa.JSON(none_as_null=True), nullable=True),
        )


def downgrade():
    for table in ("tbl_delivery_items", "tbl_download_jobs"):
        op.drop_column(table, "media")
