from dataclasses import dataclass, field

from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)


@dataclass(frozen=True, slots=True)
class Home:
    title: str
    description: str | None
    welcome: str | None
    help_text: str | None
    cover: str | None
    mini_app_url: str | None
    appearance: BotAppearance = field(default_factory=BotAppearance)
    welcome_markdown: bool = False
    help_markdown: bool = False
    bot_username: str | None = None
