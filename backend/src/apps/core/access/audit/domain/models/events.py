"""Payloads and data for this capability."""

from dataclasses import dataclass
from uuid import UUID

from src.apps.core.access.audit.domain.enums.actions import AuditAction


@dataclass(frozen=True, slots=True)
class AuditEvent:
    action: AuditAction
    target_id: int | UUID
    role_id: int | None = None
    scope_id: int | None = None
    permissions: int | None = None
    count: int | None = None
