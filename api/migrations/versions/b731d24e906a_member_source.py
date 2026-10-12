"""Retain each collection member's internal source provenance."""

import sqlalchemy as sa
from alembic import op

revision = "b731d24e906a"
down_revision = "a24d716ef890"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "tbl_delivery_items",
        sa.Column("source_url", sa.String(2048), nullable=True),
    )


def downgrade():
    op.drop_column("tbl_delivery_items", "source_url")
