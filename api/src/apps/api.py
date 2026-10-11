from papilio.api.application import create_app

from src.config.providers import infrastructure_providers
from src.config.settings import load_settings

settings = load_settings()
app = create_app(
    settings,
    providers=infrastructure_providers(settings),
    middleware=[],
    docs_url=None,
    openapi_url=None,
)
