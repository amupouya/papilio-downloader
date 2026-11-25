from papilio.infra.db.repositories.backends.postgresql import PGRepository
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from src.apps.core.downloader.credentials.domain.models.records import (
    SourceCredentialModel,
)
from src.apps.core.downloader.credentials.infra.pg.tables import (
    SourceCredentialTable,
)
from src.shared.enums.channels import DownloadChannel


class CredentialRepository(PGRepository[SourceCredentialModel]):
    table = SourceCredentialTable

    async def replace(self, channel: DownloadChannel, ciphertext: str) -> int:
        """Set a channel's encrypted cookie, keeping its stable identity."""
        statement = (
            insert(self.table)
            .values(channel=channel, ciphertext=ciphertext)
            .on_conflict_do_update(
                index_elements=[col(self.table.channel)],
                set_={"ciphertext": ciphertext, "updated_at": func.now()},
            )
            .returning(col(self.table.id))
        )
        result = await self.uow.execute(statement)
        return result.scalar_one()

    async def ciphertext(self, channel: DownloadChannel) -> str | None:
        """Read only the encrypted value for the exact channel."""
        statement = select(col(self.table.ciphertext)).where(
            col(self.table.channel) == channel
        )
        result = await self.uow.execute(statement)
        return result.scalar_one_or_none()

    async def has_credential(self, channel: DownloadChannel) -> bool:
        """Test registration by channel without selecting encrypted data."""
        result = await self.exists(col(self.table.channel) == channel)
        return result
