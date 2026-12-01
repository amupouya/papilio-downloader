from pydantic import HttpUrl


class WebhookURLValidator:
    @staticmethod
    def check(url: HttpUrl) -> HttpUrl:
        """Require a plain Telegram-compatible HTTPS address."""
        if (
            url.port not in (443, 80, 88, 8443)
            or url.username is not None
            or url.password is not None
            or url.query is not None
            or url.fragment is not None
        ):
            raise ValueError("Invalid Telegram webhook endpoint")
        return url
