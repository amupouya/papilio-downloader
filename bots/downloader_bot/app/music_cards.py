import asyncio
from collections import OrderedDict
from dataclasses import dataclass, field

from downloader_bot.interfaces import TelegramMessages
from downloader_bot.presentation_music import recognition_screen
from downloader_contracts.music import RecognitionNotice


@dataclass
class MusicCard:
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    terminal: bool = False
    users: int = 0


class MusicCards:
    def __init__(self, telegram: TelegramMessages):
        self.telegram = telegram
        self.cards: OrderedDict[tuple[int, int], MusicCard] = OrderedDict()

    async def show(self, notice: RecognitionNotice) -> bool:
        key = (notice.owner_id, notice.message_id)
        if key not in self.cards:
            if len(self.cards) >= 128:
                idle = next(
                    (
                        key
                        for key, card in self.cards.items()
                        if not card.users
                    ),
                    None,
                )
                if idle is None:
                    return False
                self.cards.pop(idle)
            self.cards[key] = MusicCard()
        self.cards.move_to_end(key)
        card = self.cards[key]
        card.users += 1
        try:
            async with card.lock:
                terminal = notice.result.status not in {"queued", "processing"}
                if card.terminal and not terminal:
                    return True
                shown = await self.telegram.edit(
                    notice.owner_id,
                    notice.message_id,
                    recognition_screen(notice.result),
                )
                if shown and terminal:
                    card.terminal = True
                return shown
        finally:
            card.users -= 1
