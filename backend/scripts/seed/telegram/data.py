from pathlib import Path

from papilio.schemas.inputs import BaseDTO

from src.apps.telegram.appearance.content.domain.dtos.records import BotText


class WelcomeSeed(BaseDTO):
    welcome_markdown: BotText


def load_welcome() -> WelcomeSeed:
    path = Path(__file__).with_name("data") / "welcome.json"
    return WelcomeSeed.model_validate_json(path.read_bytes())
