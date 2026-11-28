from dataclasses import dataclass, field

from src.apps.telegram.buttons.domain.results.appearance import (
    ButtonAppearances,
)


@dataclass(frozen=True, slots=True)
class Home:
    title: str
    description: str | None
    welcome: str | None
    help_text: str | None
    cover: str | None
    mini_app_url: str | None
    buttons: ButtonAppearances = field(default_factory=dict)
    welcome_markdown: bool = False
    help_markdown: bool = False
