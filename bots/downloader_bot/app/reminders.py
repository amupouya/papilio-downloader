from typing import Protocol

from downloader_contracts.reminders import ReminderPreference


class IReminderRequests(Protocol):
    async def register_reminders(self, owner: int) -> ReminderPreference: ...
    async def reminder_preference(
        self, owner: int, enabled: bool
    ) -> ReminderPreference: ...
