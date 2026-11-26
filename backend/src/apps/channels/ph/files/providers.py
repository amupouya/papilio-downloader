from dishka import Provider, Scope, provide

from src.apps.channels.ph.files.app.interfaces.sources import IFileSource
from src.apps.channels.ph.files.infra.http.clients import HTTPFileSource


class PHFileProvider(Provider):
    source = provide(HTTPFileSource, provides=IFileSource, scope=Scope.APP)
