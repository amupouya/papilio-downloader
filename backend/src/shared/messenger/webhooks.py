from hmac import compare_digest, digest


class WebhookSecret:
    @staticmethod
    def derive(token: str) -> str:
        """Derive a per-bot credential for inbound webhooks."""
        message = b"papilio-downloader.telegram.webhook.v1"
        return digest(token.encode(), message, "sha256").hex()

    @classmethod
    def matches(cls, token: str, proposed: str) -> bool:
        return compare_digest(cls.derive(token).encode(), proposed.encode())
