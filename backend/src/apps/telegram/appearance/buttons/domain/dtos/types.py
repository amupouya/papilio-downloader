"""Input types for this capability."""

from typing import Literal

from src.apps.telegram.appearance.buttons.domain.enums.style import ButtonStyle

type KeyboardStyle = Literal[
    ButtonStyle.PRIMARY, ButtonStyle.SUCCESS, ButtonStyle.DANGER
]
