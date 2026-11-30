"""Store welcome presets and observed Telegram inline availability."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0022"
down_revision: str | Sequence[str] | None = "0021"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tbl_telegram_bots",
        sa.Column(
            "inline_queries",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    sequence = "tbl_telegram_content_presets_id_seq"
    op.execute(
        f"CREATE SEQUENCE {sequence} START WITH 1000000000 "
        "MINVALUE 1000000000 MAXVALUE 9999999999 NO CYCLE"
    )
    op.create_table(
        "tbl_telegram_content_presets",
        sa.Column(
            "id",
            sa.BigInteger(),
            primary_key=True,
            server_default=sa.text(
                f"permute_nextval('{sequence}'::regclass, 0)"
            ),
        ),
        sa.Column("key", sa.Text(), nullable=False, unique=True),
        sa.Column("texts", JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.execute(
        f"ALTER SEQUENCE {sequence} OWNED BY tbl_telegram_content_presets.id"
    )


def downgrade() -> None:
    op.drop_table("tbl_telegram_content_presets")
    op.drop_column("tbl_telegram_bots", "inline_queries")
