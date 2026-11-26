from uuid import uuid4

import pytest
from papilio.core.config import JWTConfig

from src.apps.core.access.tokens.app.interfaces.services import ITokenService
from src.apps.core.access.tokens.domain.models.tokens import TokenIdentity
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


async def test_access_tokens_use_the_native_application_settings(
    settings: DownloaderSettings,
) -> None:
    settings.jwt = JWTConfig(
        algorithm="HS256",
        secret_key="isolated-application-test-signing-key-0123456789",
        api_secret="isolated-application-test-api-secret",
        access_token_expire_minutes=15,
    )
    app = create_api_app(settings)
    identity = TokenIdentity(
        subject="41",
        audience="admin",
        claims={"role_id": 2},
        session_id=uuid4(),
    )
    async with app.router.lifespan_context(app):
        service = await app.state.dishka_container.get(ITokenService)
        credentials = await service.issue(identity)
        access = await service.verify_access(
            credentials.access_token, audience=identity.audience
        )
        refresh = await service.verify_refresh(
            credentials.refresh_token, audience=identity.audience
        )

    assert access.identity == identity
    assert access.expires_at == credentials.access_expires_at
    assert refresh.identity.subject == identity.subject
    assert refresh.identity.session_id == identity.session_id
    assert refresh.identity.claims == {}
    assert refresh.expires_at == credentials.refresh_expires_at
