from dishka import Provider, Scope, alias, provide

from src.config.settings import Runtime
from src.modules.recognition.app.recognition import Recognitions
from src.modules.recognition.app.worker import RecognitionWorker
from src.modules.recognition.infra.audio import RecognitionProcess
from src.modules.recognition.infra.mysql import RecognitionRepository
from src.modules.recognition.interfaces import (
    AudioRecognizer,
    IRecognition,
    IRecognitionMaintenance,
    RecognitionData,
)
from src.modules.recognition.tasks.schedulers import RecognizeAudioTask
from src.modules.sources.interfaces import IHeavySourceWork


class RecognitionProvider(Provider):
    scope = Scope.REQUEST
    data = provide(RecognitionRepository, provides=RecognitionData)
    recognitions = provide(Recognitions)
    commands = alias(Recognitions, provides=IRecognition)
    maintenance = alias(Recognitions, provides=IRecognitionMaintenance)
    worker = provide(RecognitionWorker)
    task = provide(RecognizeAudioTask)

    @provide(scope=Scope.APP, provides=AudioRecognizer)
    def audio(
        self, heavy: IHeavySourceWork, config: Runtime
    ) -> RecognitionProcess:
        return RecognitionProcess(
            heavy.heavy_slots,
            config.recognition_process_seconds,
            config.recognition_sample_seconds,
        )
