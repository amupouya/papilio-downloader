import pytest
from aiogram.enums import MessageEntityType
from aiogram.types import MessageEntity

from src.apps.telegram.appearance.buttons.domain.enums.style import ButtonStyle
from src.apps.telegram.appearance.buttons.domain.models.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram_ui.interaction.domain.enums.search import SearchSource
from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)
from src.apps.telegram_ui.interaction.domain.models.home import Home
from src.apps.telegram_ui.interaction.domain.models.search import SearchResult
from src.apps.telegram_ui.interaction.tg.markdown import TelegramMarkdown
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


def test_welcome_table_renders_with_a_classic_fallback() -> None:
    source = "| قابلیت | شرح |\n|---|---|\n| دانلود | **فایل اصلی** |"
    rich = TelegramMarkdown.rich_table(source)
    assert rich is not None
    assert "<table bordered striped compact>" in rich
    assert "<thead>" not in rich
    assert "<tr><td>دانلود</td><td><b>فایل اصلی</b></td></tr>" in rich.replace(
        "\n", ""
    )
    assert "<b>دانلود</b> · <b>فایل اصلی</b>" in TelegramMarkdown.render(
        source, 4000
    )


def test_telegram_custom_emoji_uses_a_safe_fallback() -> None:
    source = "![🦋](tg://emoji?id=5368324170671202286) ![x](https://example.test/a.png)"
    assert TelegramMarkdown.render(source, 4000, custom_emoji=True) == (
        '<tg-emoji emoji-id="5368324170671202286">🦋</tg-emoji> x'
    )
    assert TelegramMarkdown.render(source, 4000) == "🦋 x"


def test_start_shows_separate_sources_even_if_inline_is_disabled() -> None:
    for enabled in (False, True):
        home = Home(
            "Bot",
            None,
            None,
            None,
            None,
            None,
            BotAppearance(inline_queries=enabled),
        )
        buttons = [row[0] for row in Menu.keys(home).inline_keyboard[:3]]
        assert len(buttons) == 3
        for item, source in zip(buttons, SearchSource, strict=True):
            assert item.switch_inline_query_current_chat == (
                f"{source.value}: " if enabled else None
            )
            assert item.callback_data == (
                None if enabled else f"padp:{source.value}"
            )

        search = SearchCard.pick(home.appearance).inline_keyboard[:3]
        assert [row[0].switch_inline_query_current_chat for row in search] == [
            item.switch_inline_query_current_chat for item in buttons
        ]


def test_start_keeps_help_and_settings_with_or_without_mini_app() -> None:
    url = "https://example.test/mini-app/"
    for mini_app in (None, url):
        home = Home("Bot", None, None, None, None, mini_app)
        buttons = [
            button for row in Menu.keys(home).inline_keyboard for button in row
        ]
        assert {item.callback_data for item in buttons} >= {
            "pad:help",
            "padsp:overview",
        }
        assert [item.web_app.url for item in buttons if item.web_app] == (
            [url] if mini_app else []
        )


def test_home_links_allow_a_user_to_add_the_bot() -> None:
    home = Home("Bot", None, None, None, None, None, bot_username="media_bot")
    links = [
        button.url
        for row in Menu.keys(home).inline_keyboard
        for button in row
        if button.url
    ]
    assert links == [
        "https://t.me/media_bot?startgroup",
        "https://t.me/media_bot?startchannel&admin=post_messages",
    ]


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
            },
            texts={"button_back": "Main menu"},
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
        buttons={
            "search_youtube": TelegramButtonAppearance(emoji="▶"),
            "search_pick": TelegramButtonAppearance(emoji="⬇"),
        },
        texts={
            "button_search_youtube": "Video search",
            "button_search_pick": "Take {number}",
            "search_prompt": "Enter another phrase",
            "search_results": "Match <{source}>",
        },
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
