import pytest
from aiogram.enums import MessageEntityType
from aiogram.types import MessageEntity

from src.apps.telegram_ui.interaction.domain.search import SearchResult
from src.apps.telegram_ui.interaction.tg.presentation import SearchCard
from src.apps.telegram_ui.updates.domain.secret import WebhookSecret

pytestmark = pytest.mark.unit


def test_webhook_secret_is_bound_to_the_bot_token() -> None:
    a = WebhookSecret.derive("100:first_token")
    assert len(a) == 64
    assert WebhookSecret.matches("100:first_token", a)
    assert not WebhookSecret.matches("100:rotated_token", a)
    assert not WebhookSecret.matches("100:first_token", "☃")


def test_search_card_escapes_titles_and_recovers_the_selected_link() -> None:
    hits = (SearchResult("A < B & C", "https://youtu.be/abcdefghijk"),)
    assert "A &lt; B &amp; C" in SearchCard.text("YouTube", hits)
    entities = [
        MessageEntity(type=MessageEntityType.BOLD, offset=0, length=7),
        MessageEntity(
            type=MessageEntityType.TEXT_LINK,
            offset=9,
            length=4,
            url="https://youtu.be/abcdefghijk",
        ),
    ]
    assert SearchCard.link(entities, 0) == hits[0].url
    assert SearchCard.link(entities, 1) is None
