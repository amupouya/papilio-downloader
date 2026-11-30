from collections.abc import Awaitable, Callable
from functools import partial

from papilio.infra.db.uow import PGUnitOfWork

from scripts.seed.telegram.data import load_welcome
from scripts.seed.telegram.welcome import seed_welcome


def registered_seeds() -> dict[str, Callable[[PGUnitOfWork], Awaitable[int]]]:
    return {"telegram.welcome": partial(seed_welcome, data=load_welcome())}
