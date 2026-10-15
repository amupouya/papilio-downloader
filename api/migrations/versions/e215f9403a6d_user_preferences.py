"""Optional per-user media and quality preferences."""

import sqlalchemy as sa
from alembic import op

revision = "e215f9403a6d"
down_revision = "e43ca86125b9"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tbl_user_preferences",
        sa.Column("owner_id", sa.BigInteger(), primary_key=True),
        sa.Column("mode", sa.String(8), nullable=False),
        sa.Column("max_height", sa.Integer(), nullable=True),
    )


def downgrade():
    op.drop_table("tbl_user_preferences")
