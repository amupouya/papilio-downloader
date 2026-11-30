from collections.abc import Awaitable, Callable
from functools import partial

from papilio.infra.db.uow import PGUnitOfWork

from scripts.seed.telegram.data import (
    load_interaction,
    load_localized,
    load_welcome,
)
from scripts.seed.telegram.presets import seed_preset


def registered_seeds() -> dict[str, Callable[[PGUnitOfWork], Awaitable[int]]]:
    return {
        "telegram.welcome": partial(
            seed_preset, key="welcome", data=load_welcome()
        ),
        "telegram.interaction": partial(
            seed_preset, key="interaction", data=load_interaction()
        ),
        "telegram.presentation": partial(
            seed_preset,
            key="presentation",
            data=load_localized("presentation.json"),
        ),
        "telegram.preferences": partial(
            seed_preset,
            key="preferences",
            data=load_localized("preferences.json"),
        ),
        "telegram.shared_chats": partial(
            seed_preset,
            key="shared_chats",
            data=load_localized("shared_chats.json"),
        ),
    }
