"""Validate the typed search input."""

from datetime import datetime

from papilio.errors.exceptions import ValidationException

from src.apps.core.access.audit.domain.dtos.search import AuditSearch


class AuditSearchValidator:
    @staticmethod
    def check(data: AuditSearch) -> AuditSearch:
        """Require the exclusive upper bound to follow the lower bound."""
        AuditSearchValidator._check_range(data.since, data.until)
        return data

    @staticmethod
    def _check_range(since: datetime | None, until: datetime | None) -> None:
        """Validate the inclusive lower and exclusive upper time filters."""
        if since is not None and until is not None and until <= since:
            raise ValidationException(
                message="Until must be after since",
                message_code="invalid_audit_range",
                loc=["until"],
            )
