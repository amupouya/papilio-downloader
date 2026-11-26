from papilio.errors.exceptions import UnAuthorizedException


def invalid_mini_app_session() -> UnAuthorizedException:
    """Describe rejected credentials without exposing their contents."""
    return UnAuthorizedException(
        message="Invalid or expired Telegram Mini App session",
        message_code="mini_app_invalid_session",
    )
