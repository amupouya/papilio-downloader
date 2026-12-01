"""Pure self-account eligibility, ownership and contact-edit policies."""

from papilio.errors.exceptions import (
    ForbiddenException,
    UnAuthorizedException,
    ValidationException,
)

from src.apps.core.access.users.domain.dtos.crud import UserUpdate
from src.apps.core.access.users.domain.models.db import UserModel


class ProfileValidator:
    @staticmethod
    def require_active_user(user: UserModel | None) -> UserModel:
        """Require an available account for self-profile access.

        Args:
            user: Authoritative user lookup result, or None when missing.

        Returns:
            The unchanged active account.

        Raises:
            UnAuthorizedException: The account is absent or inactive.
        """
        if user is None or not user.is_active:
            raise UnAuthorizedException(
                message="Account is unavailable",
                message_code="account_unavailable",
            )
        return user

    @staticmethod
    def validate_self_account(user_id: int, target_id: int) -> None:
        """Require the path target to match the authenticated self account.

        Args:
            user_id: Internal account ID from verified access and sudo.
            target_id: Positive target ID from the HTTP path.

        Returns:
            None when the two identities match.

        Raises:
            ForbiddenException: The caller targets a different account.
        """
        if user_id != target_id:
            raise ForbiddenException(
                message="Only your own account is allowed",
                message_code="self_account_required",
            )

    @staticmethod
    def protect_owner(user: UserModel) -> None:
        """Protect the bootstrap administrator from destructive account edits.

        Args:
            user: Account proposed for the change.

        Returns:
            None when the account may be changed.

        Raises:
            ForbiddenException: The account is a Super Admin.
        """
        if user.is_super_admin:
            raise ForbiddenException(
                message="The Super Admin account is protected",
                message_code="super_admin_protected",
            )

    @staticmethod
    def validate_contact_fields(data: UserUpdate) -> None:
        """Keep contact changes disabled until their verification flow exists.

        Args:
            data: Validated general account patch with native field presence.

        Returns:
            None when mobile and email were omitted; explicit null is supplied.

        Raises:
            ValidationException: The patch supplies either contact field.
        """
        if {"mobile", "email"} & data.model_fields_set:
            raise ValidationException(
                message="Contact updates require a separate verification flow",
                message_code="contact_update_unavailable",
                loc=[],
            )
