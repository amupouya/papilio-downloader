from dishka import Provider, Scope, provide

from src.apps.channels.ph.streams.app.interfaces.transfers import (
    IManifestTransfer,
)
from src.apps.channels.ph.streams.infra.http.transfers import ManifestTransfer


class PHStreamProvider(Provider):
    transfer = provide(
        ManifestTransfer, provides=IManifestTransfer, scope=Scope.APP
    )
