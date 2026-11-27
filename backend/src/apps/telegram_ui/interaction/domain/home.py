from dataclasses import dataclass

from src.apps.telegram.buttons.domain.results.appearance import (
    TelegramButtonAppearance,
)


@dataclass(frozen=True, slots=True)
class Home:
    title: str
    description: str | None
    welcome: str | None
    help_text: str | None
    cover: str | None
    mini_app_url: str | None
    search_button: TelegramButtonAppearance
    welcome_markdown: bool = False
    help_markdown: bool = False
    cover_file_id: int | None = None
