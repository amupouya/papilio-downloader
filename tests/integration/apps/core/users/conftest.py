from collections.abc import AsyncIterator

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI


@pytest.fixture
async def user_container(app: FastAPI) -> AsyncIterator[AsyncContainer]:
    async with app.router.lifespan_context(app):
        yield app.state.dishka_container
