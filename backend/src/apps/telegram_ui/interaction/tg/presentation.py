from collections.abc import Sequence
from html import escape

from aiogram.enums import MessageEntityType
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MessageEntity,
    WebAppInfo,
)

from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.domain.models.delivery import (
    DeliveryAccepted,
    DeliveryCheck,
)
from src.apps.telegram_ui.interaction.app.helper.copy import BotCopy
from src.apps.telegram_ui.interaction.domain.enums.copy import CopyKey
from src.apps.telegram_ui.interaction.domain.enums.search import SearchSource
from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)
from src.apps.telegram_ui.interaction.domain.models.home import Home
from src.apps.telegram_ui.interaction.domain.models.search import SearchResult
from src.apps.telegram_ui.interaction.tg.bindings import (
    DeliveryPick,
    MenuAction,
    ProviderPick,
    ResultPick,
    SettingsPage,
)
from src.apps.telegram_ui.interaction.tg.buttons import ButtonRenderer
from src.apps.telegram_ui.interaction.tg.markdown import TelegramMarkdown


class Menu:
    @staticmethod
    def text(home: Home, *, custom_emoji: bool = False) -> str:
        welcome = home.welcome or ""
        body = (
            TelegramMarkdown.render(welcome, 3400, custom_emoji=custom_emoji)
            if home.welcome_markdown
            else escape(welcome[:3400])
        )
        parts = (
            f"<b>{escape(home.title)}</b>",
            escape(home.description or ""),
            body,
        )
        return "\n\n".join(part for part in parts if part)

    @staticmethod
    def rich(home: Home) -> str | None:
        result = None
        if home.welcome and home.welcome_markdown:
            body = TelegramMarkdown.rich_table(home.welcome)
            if body is not None:
                description = (
                    f"<p>{escape(home.description)}</p>"
                    if home.description
                    else ""
                )
                result = f"<h2>{escape(home.title)}</h2>{description}{body}"
        return result

    @staticmethod
    def keys(home: Home) -> InlineKeyboardMarkup:
        rows = SearchCard.sources(home.appearance)
        rows.append(
            [
                ButtonRenderer.inline(
                    home.appearance,
                    ButtonKey.SETTINGS,
                    callback_data=SettingsPage(field="overview").pack(),
                )
            ]
        )
        actions = []
        if home.mini_app_url:
            actions.append(
                ButtonRenderer.inline(
                    home.appearance,
                    ButtonKey.MINI_APP,
                    web_app=WebAppInfo(url=home.mini_app_url),
                )
            )
        actions.append(
            ButtonRenderer.inline(
                home.appearance,
                ButtonKey.HELP,
                callback_data=MenuAction(action="help").pack(),
            )
        )
        rows.append(actions)
        if home.bot_username:
            bot_url = f"https://t.me/{home.bot_username}"
            rows.append(
                [
                    ButtonRenderer.inline(
                        home.appearance,
                        ButtonKey.ADD_TO_GROUP,
                        "Add to group",
                        url=f"{bot_url}?startgroup",
                    ),
                    ButtonRenderer.inline(
                        home.appearance,
                        ButtonKey.ADD_TO_CHANNEL,
                        "Add to channel",
                        url=f"{bot_url}?startchannel&admin=post_messages",
                    ),
                ]
            )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def sources(appearance: BotAppearance) -> str:
        markdown = appearance.texts.get("sources_markdown")
        plain = appearance.texts.get("sources")
        return (
            TelegramMarkdown.render(markdown, 4000)
            if markdown
            else escape(
                plain
                or BotCopy.label(appearance, ButtonKey.SOURCES, "Sources")
            )
        )

    @staticmethod
    def rich_sources(appearance: BotAppearance) -> str | None:
        markdown = appearance.texts.get("sources_markdown")
        return TelegramMarkdown.rich_table(markdown) if markdown else None

    @staticmethod
    def help(home: Home) -> str:
        help_text = home.help_text or ""
        body = (
            TelegramMarkdown.render(help_text, 4000)
            if home.help_markdown
            else escape(help_text[:4000])
        )
        title = escape(
            BotCopy.text(home.appearance, CopyKey.HELP_HEADING)[:80]
        )
        return f"<b>{title}</b>\n\n{body}"

    @staticmethod
    def back(buttons: BotAppearance) -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    ButtonRenderer.inline(
                        buttons,
                        ButtonKey.BACK,
                        callback_data=MenuAction(action="home").pack(),
                    )
                ]
            ]
        )


class SearchCard:
    labels = {
        SearchSource.YOUTUBE: "YouTube",
        SearchSource.SOUNDCLOUD: "SoundCloud",
        SearchSource.PINTEREST: "Pinterest",
    }
    keys = {
        SearchSource.YOUTUBE: ButtonKey.SEARCH_YOUTUBE,
        SearchSource.SOUNDCLOUD: ButtonKey.SEARCH_SOUNDCLOUD,
        SearchSource.PINTEREST: ButtonKey.SEARCH_PINTEREST,
    }

    @classmethod
    def pick(cls, buttons: BotAppearance) -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=cls.sources(buttons)
            + Menu.back(buttons).inline_keyboard
        )

    @classmethod
    def sources(
        cls, buttons: BotAppearance
    ) -> list[list[InlineKeyboardButton]]:
        inline = buttons.inline_queries
        return [
            [
                ButtonRenderer.inline(
                    buttons,
                    cls.keys[source],
                    title,
                    callback_data=None
                    if inline
                    else ProviderPick(source=source).pack(),
                    switch_inline_query_current_chat=f"{source.value}: "
                    if inline
                    else None,
                )
            ]
            for source, title in cls.labels.items()
        ]

    @classmethod
    def prompt(
        cls, source: SearchSource, appearance: BotAppearance | None = None
    ) -> str:
        copy = appearance or BotAppearance()
        return (
            f"🔎 {cls.labels[source]}\n"
            + BotCopy.text(copy, CopyKey.SEARCH_PROMPT)[:3700]
        )

    @classmethod
    def source_from_prompt(cls, text: str) -> SearchSource | None:
        heading = text.partition("\n")[0]
        selected = None
        for source in cls.labels:
            if heading == cls.prompt(source).partition("\n")[0]:
                selected = source
                break
        return selected

    @staticmethod
    def text(
        source: str,
        hits: tuple[SearchResult, ...],
        appearance: BotAppearance | None = None,
    ) -> str:
        copy = appearance or BotAppearance()
        heading = BotCopy.text(
            copy, CopyKey.SEARCH_RESULTS, variables={"source": source}
        )
        lines = [f"<b>{escape(heading[:160])}</b>", ""]
        for index, hit in enumerate(hits, 1):
            title = escape(hit.title[:125])
            href = escape(hit.url, quote=True)
            line = f'{index:02d}  <a href="{href}">{title}</a>'
            byline = hit.artist or hit.creator
            if byline:
                line += f"\n       <i>{escape(byline[:80])}</i>"
            if hit.duration_seconds is not None and hit.duration_seconds >= 0:
                minute, second = divmod(int(hit.duration_seconds), 60)
                line += f"  ·  <code>{minute}:{second:02d}</code>"
            lines.extend((line, ""))
        return "\n".join(lines).rstrip()

    @staticmethod
    def actions(count: int, buttons: BotAppearance) -> InlineKeyboardMarkup:
        picks = [
            ButtonRenderer.inline(
                buttons,
                ButtonKey.SEARCH_PICK,
                str(index + 1),
                callback_data=ResultPick(index=index).pack(),
            )
            for index in range(count)
        ]
        rows = [picks[i : i + 3] for i in range(0, len(picks), 3)]
        rows.append(
            [
                ButtonRenderer.inline(
                    buttons,
                    ButtonKey.SEARCH_AGAIN,
                    callback_data=MenuAction(action="search").pack(),
                )
            ]
        )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def link(entities: Sequence[MessageEntity], index: int) -> str | None:
        links = [
            item.url
            for item in entities
            if item.type == MessageEntityType.TEXT_LINK
        ]
        return links[index] if 0 <= index < len(links) else None


class DeliveryCard:
    labels = {
        DeliveryStatus.WAITING: CopyKey.STATUS_WAITING,
        DeliveryStatus.SENDING: CopyKey.STATUS_SENDING,
        DeliveryStatus.SENT: CopyKey.STATUS_SENT,
        DeliveryStatus.PARTIAL: CopyKey.STATUS_PARTIAL,
        DeliveryStatus.EMPTY: CopyKey.STATUS_EMPTY,
        DeliveryStatus.FAILED: CopyKey.STATUS_FAILED,
        DeliveryStatus.UNKNOWN: CopyKey.STATUS_UNKNOWN,
    }

    @staticmethod
    def accepted(result: DeliveryAccepted, appearance: BotAppearance) -> str:
        if not result.accepted:
            outcome = escape(
                BotCopy.text(appearance, CopyKey.REQUEST_EMPTY)[:3600]
            )
        else:
            first = BotCopy.text(
                appearance,
                CopyKey.REQUEST_ACCEPTED,
                variables={"count": str(result.accepted)},
            )
            skipped = (
                BotCopy.text(
                    appearance,
                    CopyKey.REQUEST_SKIPPED,
                    variables={"count": str(result.rejected)},
                )
                if result.rejected
                else ""
            )
            title = escape(
                BotCopy.text(appearance, CopyKey.REQUEST_HEADING)[:140]
            )
            tracking = escape(BotCopy.text(appearance, CopyKey.TRACKING)[:140])
            outcome = (
                f"📥 <b>{title}</b>\n\n"
                f"{escape(first[:1900])}\n{escape(skipped[:900])}\n"
                f"{tracking} <code>{result.id}</code>"
            )
        return outcome

    @staticmethod
    def key(id: int, buttons: BotAppearance) -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    ButtonRenderer.inline(
                        buttons,
                        ButtonKey.DOWNLOAD_STATUS,
                        callback_data=DeliveryPick(id=id).pack(),
                    )
                ]
            ]
        )

    @classmethod
    def status(cls, check: DeliveryCheck, appearance: BotAppearance) -> str:
        progress = BotCopy.text(
            appearance,
            CopyKey.STATUS_PROGRESS,
            variables={"ready": str(check.ready), "total": str(check.total)},
        )
        label = BotCopy.text(appearance, cls.labels[check.status])
        return f"{label} · {progress}"[:200]
