import pytest
from aiogram.enums import ButtonStyle, MessageEntityType
from aiogram.types import MessageEntity

from src.apps.telegram.appearance.buttons.domain.results.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram_ui.interaction.domain.appearance import BotAppearance
from src.apps.telegram_ui.interaction.domain.home import Home
from src.apps.telegram_ui.interaction.domain.search import (
    SearchResult,
    SearchSource,
)
from src.apps.telegram_ui.interaction.tg.presentation import Menu, SearchCard
from src.shared.messenger.webhooks import WebhookSecret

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


def test_menu_formats_opted_in_markdown_without_rendering_injected_html() -> (
    None
):
    home = Home(
        "Bot <name>",
        None,
        "**سلام**\n\n1. *راهنما*\n2. [بیشتر](https://example.com/)",
        "<img src=x> [bad](javascript:alert%281%29)\n\n```\na < b\n```",
        None,
        None,
        welcome_markdown=True,
        help_markdown=True,
    )
    welcome = Menu.text(home)
    assert "Bot &lt;name&gt;" in welcome
    assert (
        '<b>سلام</b>\n\n1. <i>راهنما</i>\n2. <a href="https://example.com/">بیشتر</a>'
        in welcome
    )
    help_text = Menu.help(home)
    assert "&lt;img src=x&gt;" in help_text
    assert 'href="javascript:' not in help_text
    assert "<pre>a &lt; b</pre>" in help_text


def test_existing_plain_text_remains_literal() -> None:
    home = Home(
        "Bot",
        None,
        "**welcome**",
        "**help**",
        None,
        None,
    )
    assert "**welcome**" in Menu.text(home)
    assert "**help**" in Menu.help(home)


def test_provider_buttons_keep_routing_and_independent_appearance() -> None:
    keyboard = SearchCard.pick(
        BotAppearance(
            buttons={
                "search_youtube": TelegramButtonAppearance(
                    style=ButtonStyle.DANGER, emoji="🎞"
                ),
                "search_soundcloud": TelegramButtonAppearance(
                    style=ButtonStyle.SUCCESS, icon_custom_emoji_id="247"
                ),
                "back": TelegramButtonAppearance(emoji="↩"),
            }
        )
    ).inline_keyboard
    youtube, soundcloud, pinterest, back = (row[0] for row in keyboard)
    assert (youtube.callback_data, youtube.text, youtube.style) == (
        "padp:youtube",
        "🎞 YouTube",
        ButtonStyle.DANGER,
    )
    assert (
        soundcloud.callback_data,
        soundcloud.text,
        soundcloud.icon_custom_emoji_id,
    ) == ("padp:soundcloud", "SoundCloud", "247")
    assert pinterest.callback_data == "padp:pinterest"
    assert back.text.startswith("↩ ")


def test_named_copy_applies_without_breaking_provider_reply_routing() -> None:
    appearance = BotAppearance(
        texts={
            "button_search_youtube": "Video search",
            "button_search_pick": "Take {number}",
            "search_prompt": "Enter another phrase",
            "search_results": "Match <{source}>",
        }
    )
    youtube = SearchCard.pick(appearance).inline_keyboard[0][0]
    assert youtube.text == "▶ Video search"
    assert youtube.callback_data == "padp:youtube"
    assert SearchCard.actions(2, appearance).inline_keyboard[0][1].text == (
        "⬇ Take 2"
    )
    prompt = SearchCard.prompt(SearchSource.SOUNDCLOUD, appearance)
    assert prompt.endswith("Enter another phrase")
    assert SearchCard.source_from_prompt(prompt) is SearchSource.SOUNDCLOUD
    assert "Match &lt;SoundCloud&gt;" in SearchCard.text(
        "SoundCloud", (), appearance
    )
