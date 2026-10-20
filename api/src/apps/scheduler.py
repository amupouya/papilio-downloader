from src.config.providers import task_providers
from src.config.settings import load_settings
from src.config.task_application import create_task_app

settings = load_settings()
app = create_task_app(
    settings.tasks,
    providers=task_providers(settings),
    modules=settings.app.modules,
)
broker, scheduler = app.broker, app.scheduler
