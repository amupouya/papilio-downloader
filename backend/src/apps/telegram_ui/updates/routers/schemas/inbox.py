from papilio.schemas.inputs import BaseDTO

from src.apps.telegram.connections.webhooks.routers.schemas.types import (
    WebhookUrlInput,
)


class ManagedInbox(BaseDTO):
    base_url: WebhookUrlInput
