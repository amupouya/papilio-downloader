from datetime import timedelta
from urllib.parse import parse_qsl

from aiogram.utils.web_app import safe_parse_webapp_init_data
from papilio.utils.dates import utc_now
from pydantic import SecretStr

from src.apps.telegram_ui.miniapp.domain.errors import invalid_mini_app_session


class AiogramMiniAppProof:
    max_age = timedelta(minutes=5)
    clock_skew = timedelta(seconds=30)

    def verify(self, token: SecretStr, init_data: SecretStr) -> int:
        """Validate the SDK signature, freshness and signed human user.

        Args:
            token: Credential of the bot identified by the route.
            init_data: Bounded original launch data received from Telegram.
        Returns:
            Positive Telegram user identity.
        Raises:
            UnAuthorizedException: Invalid signature, format or freshness.
        """
        raw = init_data.get_secret_value()
        try:
            fields = parse_qsl(raw, strict_parsing=True, max_num_fields=32)
            if len(dict(fields)) != len(fields) or any(
                "\n" in field or "\r" in field
                for pair in fields
                for field in pair
            ):
                raise ValueError("Ambiguous Telegram launch data")
            signed = safe_parse_webapp_init_data(token.get_secret_value(), raw)
        except (ValueError, RecursionError):
            raise invalid_mini_app_session() from None

        if signed.auth_date.tzinfo is None:
            raise invalid_mini_app_session()
        age = utc_now() - signed.auth_date
        user = signed.user
        if (
            user is None
            or user.is_bot
            or user.id <= 0
            or not -self.clock_skew <= age <= self.max_age
        ):
            raise invalid_mini_app_session()
        return user.id
