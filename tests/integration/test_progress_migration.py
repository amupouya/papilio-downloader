import os
import subprocess
import sys
from datetime import datetime
from uuid import uuid4

import pytest
from sqlalchemy import MetaData, Table, create_engine, insert, select
from sqlalchemy.pool import NullPool

pytestmark = pytest.mark.integration


def test_progress_migration_preserves_legacy_data_and_old_writers():
    dsn = os.getenv("PD_TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Requires isolated downloader_test MySQL")
    if not dsn.endswith("/downloader_test"):
        raise ValueError("Only the isolated test database is allowed")
    env = dict(
        os.environ,
        PD_DATABASE_URL=dsn,
        PYTHONPATH="api:bots:packages/contracts",
        PD_SERVICE_KEY="migration-test-only-service-key-0000000",
    )

    def migrate(*args):
        subprocess.run(
            [sys.executable, "-m", "alembic", "-c", "api/alembic.ini", *args],
            env=env,
            check=True,
            capture_output=True,
            timeout=30,
        )

    engine = create_engine(
        dsn.replace("mysql+aiomysql:", "mysql+pymysql:"), poolclass=NullPool
    )
    id = str(uuid4())
    try:
        migrate("downgrade", "base")
        migrate("upgrade", "7bffa9ce65bd")
        old = Table("tbl_download_jobs", MetaData(), autoload_with=engine)
        legacy = dict(
            id=id,
            owner_id=123,
            request_key="legacy",
            url="https://example.com/video",
            status="completed",
            bytes=42,
            filename="legacy.mp4",
            error=None,
            token=None,
            receipt=777,
            cancel_requested=False,
            lease_until=None,
            created_at=datetime(2026, 10, 1),
        )
        with engine.begin() as connection:
            connection.execute(insert(old).values(**legacy))
        migrate("upgrade", "head")
        upgraded = Table("tbl_download_jobs", MetaData(), autoload_with=engine)
        with engine.begin() as connection:
            row = (
                connection.execute(select(upgraded).where(upgraded.c.id == id))
                .mappings()
                .one()
            )
            assert row["receipt"] == 777 and row["bytes"] == 42
            assert (
                row["progress_percent"] is None and row["completed_items"] == 0
            )
            # The previous release does not know the new columns.
            connection.execute(
                insert(old).values(
                    **dict(legacy, id=str(uuid4()), request_key="old-writer")
                )
            )
        migrate("downgrade", "7bffa9ce65bd")
        with engine.connect() as connection:
            assert (
                connection.execute(
                    select(old.c.receipt).where(old.c.id == id)
                ).scalar_one()
                == 777
            )
        migrate("upgrade", "head")
    finally:
        engine.dispose()
