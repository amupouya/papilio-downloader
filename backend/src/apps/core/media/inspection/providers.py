from dishka import Provider, Scope, provide

from src.apps.core.media.inspection.app.interfaces.files import IMediaInspector
from src.apps.core.media.inspection.infra.ffprobe.files import FFprobeInspector


class MediaInspectionProvider(Provider):
    scope = Scope.APP
    inspector = provide(FFprobeInspector, provides=IMediaInspector)
