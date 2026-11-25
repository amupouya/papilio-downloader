"""Create encrypted source credentials."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "CREATE SEQUENCE tbl_source_credentials_id_seq "
        "START WITH 1000000000 MINVALUE 1000000000 "
        "MAXVALUE 9999999999 NO CYCLE"
    )
    op.create_table(
        "tbl_source_credentials",
        sa.Column(
            "id",
            sa.BigInteger(),
            server_default=sa.text(
                "permute_nextval('tbl_source_credentials_id_seq'::regclass, 0)"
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
        sa.Column("channel", sa.String(length=55), nullable=False),
        sa.Column("ciphertext", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("channel"),
    )
    op.execute(
        "ALTER SEQUENCE tbl_source_credentials_id_seq "
        "OWNED BY tbl_source_credentials.id"
    )


def downgrade() -> None:
    op.drop_table("tbl_source_credentials")
