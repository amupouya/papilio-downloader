import asyncio
import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from papilio.infra.db.tools.decorators import transactional
from pydantic import SecretBytes

from src.config.settings import Runtime
from src.modules.source_auth.domain.changes import (
    CheckClaim,
    SessionImport,
    SessionUpdate,
)
from src.modules.source_auth.domain.cookies import parse_export
from src.modules.source_auth.domain.records import (
    ProbeResult,
    SessionCredential,
    SessionFailure,
    SessionRecord,
)
from src.modules.source_auth.interfaces import (
    SessionCipher,
    SessionData,
    SessionProbe,
)


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class SourceSessions:
    def __init__(
        self,
        repository: SessionData,
        cipher: SessionCipher,
        probe: SessionProbe,
        config: Runtime,
    ):
        self.repository, self.cipher = repository, cipher
        self.probe, self.config = probe, config

    def next_check(
        self, instant: datetime, expiration: datetime | None
    ) -> datetime:
        planned = instant + timedelta(
            seconds=self.config.source_session_check_seconds
        )
        if expiration is not None:
            planned = min(
                planned,
                expiration
                - timedelta(
                    seconds=self.config.source_session_refresh_grace_seconds
                ),
            )
        return max(instant + timedelta(seconds=60), planned)

    async def import_cookie(
        self, provider: str, alias: str, cookies: SecretBytes
    ) -> SessionRecord:
        if (
            provider != "youtube"
            or re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", alias) is None
        ):
            raise SessionFailure("invalid_source_account")
        instant = now()
        parsed = await asyncio.to_thread(
            parse_export,
            cookies.get_secret_value(),
            self.config.source_session_max_cookie_bytes,
            instant,
        )
        sealed = await asyncio.to_thread(
            self.cipher.seal, parsed.data, provider, alias
        )
        record = await self._import(
            SessionImport(
                id=str(uuid4()),
                provider=provider,
                alias=alias,
                encrypted_cookies=sealed,
                encryption_key_id=self.config.source_session_key_id,
                expires_at=parsed.expires_at,
                next_check_at=instant,
                created_at=instant,
                updated_at=instant,
            )
        )
        return record

    @transactional
    async def _import(self, change: SessionImport) -> SessionRecord:
        await self.repository.import_session(change)
        record = await self.repository.by_alias(change.provider, change.alias)
        assert record is not None
        return record

    @transactional
    async def status(self, provider: str, alias: str) -> SessionRecord | None:
        record = await self.repository.by_alias(provider, alias)
        return record

    @transactional
    async def _get(self, id: str) -> SessionRecord | None:
        record = await self.repository.get(id)
        return record

    async def credential(self, record: SessionRecord) -> SessionCredential:
        raw = await asyncio.to_thread(
            self.cipher.open,
            record.encrypted_cookies,
            record.encryption_key_id,
            record.provider,
            record.alias,
        )
        return SessionCredential(
            record.id,
            record.provider,
            record.alias,
            record.version,
            SecretBytes(raw),
        )

    async def checkout(
        self, provider: str, alias: str
    ) -> SessionCredential | None:
        record = await self.status(provider, alias)
        if record is None or record.status in {"disabled", "login_required"}:
            return None
        if record.expires_at is not None and record.expires_at <= now():
            return None
        credential = await self.credential(record)
        return credential

    @transactional
    async def disable(self, provider: str, alias: str) -> bool:
        record = await self.repository.by_alias(provider, alias)
        if record is None:
            return False
        instant = now()
        changed = await self.repository.change(
            record.id,
            record.version,
            SessionUpdate(
                encrypted_cookies=record.encrypted_cookies,
                encryption_key_id=record.encryption_key_id,
                expires_at=record.expires_at,
                version=record.version + 1,
                status="disabled",
                last_verified_at=record.last_verified_at,
                last_checked_at=record.last_checked_at,
                last_transfer_at=record.last_transfer_at,
                last_error=None,
                next_check_at=instant,
                updated_at=instant,
            ),
        )
        return changed

    @transactional
    async def _save(
        self,
        id: str,
        version: int,
        change: SessionUpdate,
        token: str | None = None,
    ) -> bool:
        changed = await self.repository.change(id, version, change, token)
        return changed

    async def renewed(
        self, material: SessionCredential, cookies: SecretBytes
    ) -> bool:
        record = await self._get(material.id)
        if record is None or record.version != material.version:
            return False
        instant = now()
        parsed = await asyncio.to_thread(
            parse_export,
            cookies.get_secret_value(),
            self.config.source_session_max_cookie_bytes,
            instant,
        )
        sealed = await asyncio.to_thread(
            self.cipher.seal, parsed.data, material.provider, material.alias
        )
        changed = await self._save(
            material.id,
            material.version,
            SessionUpdate(
                encrypted_cookies=sealed,
                encryption_key_id=self.config.source_session_key_id,
                expires_at=parsed.expires_at,
                version=material.version + 1,
                status=record.status,
                last_verified_at=record.last_verified_at,
                last_checked_at=record.last_checked_at,
                last_transfer_at=instant,
                last_error=record.last_error,
                next_check_at=min(
                    record.next_check_at,
                    self.next_check(instant, parsed.expires_at),
                ),
                updated_at=instant,
            ),
        )
        return changed

    @transactional
    async def due(self) -> list[str]:
        result = await self.repository.due(
            now(), ("active", "unverified", "unavailable"), 10
        )
        return result

    async def request_check(self, material: SessionCredential) -> bool:
        record = await self._get(material.id)
        if record is None or record.version != material.version:
            return False
        instant = now()
        changed = await self._save(
            material.id,
            material.version,
            SessionUpdate(
                encrypted_cookies=record.encrypted_cookies,
                encryption_key_id=record.encryption_key_id,
                expires_at=record.expires_at,
                version=material.version + 1,
                status=record.status,
                last_verified_at=record.last_verified_at,
                last_checked_at=record.last_checked_at,
                last_transfer_at=record.last_transfer_at,
                last_error="source_requires_auth",
                next_check_at=instant,
                updated_at=instant,
            ),
        )
        return changed

    @transactional
    async def _claim(self, id: str, token: str) -> SessionRecord | None:
        record = await self.repository.get(id, lock=True)
        instant = now()
        if (
            record is None
            or record.status == "disabled"
            or (
                record.check_lease_until is not None
                and record.check_lease_until > instant
            )
        ):
            return None
        claimed = await self.repository.claim(
            id,
            record.version,
            CheckClaim(
                check_token=token,
                check_lease_until=instant
                + timedelta(
                    seconds=self.config.source_session_probe_seconds + 30
                ),
                next_check_at=instant
                + timedelta(seconds=self.config.source_session_retry_seconds),
            ),
        )
        return record if claimed else None

    async def check(self, id: str) -> bool:
        token = str(uuid4())
        record = await self._claim(id, token)
        if record is None:
            return False
        try:
            material = await self.credential(record)
            result = await self.probe.verify(material)
        except (ValueError, OSError) as error:
            result = ProbeResult(
                "login_required"
                if str(error)
                in {"source_login_required", "invalid_cookie_export"}
                else "unavailable"
            )
        instant = now()
        payload = record.encrypted_cookies
        key_id = record.encryption_key_id
        expiration = record.expires_at
        if result.cookies is not None:
            try:
                parsed = await asyncio.to_thread(
                    parse_export,
                    result.cookies.get_secret_value(),
                    self.config.source_session_max_cookie_bytes,
                    instant,
                )
                payload = await asyncio.to_thread(
                    self.cipher.seal,
                    parsed.data,
                    record.provider,
                    record.alias,
                )
                expiration = parsed.expires_at
                key_id = self.config.source_session_key_id
            except ValueError:
                result = ProbeResult("login_required")
        verified = result.outcome == "verified"
        changed = await self._save(
            record.id,
            record.version,
            SessionUpdate(
                encrypted_cookies=payload,
                encryption_key_id=key_id,
                expires_at=expiration,
                version=record.version + 1,
                status="active" if verified else result.outcome,
                last_verified_at=instant
                if verified
                else record.last_verified_at,
                last_checked_at=instant,
                last_transfer_at=record.last_transfer_at,
                last_error=None if verified else result.outcome,
                next_check_at=self.next_check(instant, expiration)
                if verified
                else instant
                + timedelta(seconds=self.config.source_session_retry_seconds),
                updated_at=instant,
            ),
            token,
        )
        return changed
