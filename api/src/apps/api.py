from contextlib import asynccontextmanager

from fastapi import FastAPI
from papilio.api.application import create_app
from papilio_tasks.apps.schedulers.redis import create_app as create_tasks

from src.config.providers import infrastructure_providers, task_providers
from src.config.settings import load_settings

settings = load_settings()
tasks = create_tasks(
    settings.tasks,
    providers=task_providers(settings),
    modules=settings.app.modules,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await tasks.connect()
    try:
        yield
    finally:
        await tasks.stop()


app = create_app(
    settings,
    providers=infrastructure_providers(settings),
    middleware=[],
    lifespan=lifespan,
    docs_url=None,
    openapi_url=None,
)
