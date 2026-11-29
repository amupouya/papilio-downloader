from papilio.schemas.inputs import BaseDTO

from src.apps.telegram.connections.webhooks.domain.dtos.registration import (
    WebhookURL,
)


class ManagedInbox(BaseDTO):
    base_url: WebhookURL
