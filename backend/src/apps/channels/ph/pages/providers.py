from dishka import Provider, Scope, provide

from src.apps.channels.ph.pages.app.interfaces.extractors import IPageExtractor
from src.apps.channels.ph.pages.infra.http.extractors import HTMLMediaExtractor


class PHPageProvider(Provider):
    extractor = provide(
        HTMLMediaExtractor, provides=IPageExtractor, scope=Scope.APP
    )
