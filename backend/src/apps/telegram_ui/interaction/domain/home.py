from dataclasses import dataclass, field

from .appearance import BotAppearance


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
    inline_queries: bool = False
