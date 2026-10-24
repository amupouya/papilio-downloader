from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends, Path

from downloader_contracts.reminders import ReminderPreference
from src.config.security import authenticated
from src.modules.engagement.app.commands import EngagementCommands

router = APIRouter(
    prefix="/internal/reminders", dependencies=[Depends(authenticated)]
)


@router.post("/{owner}", response_model=ReminderPreference)
@inject
async def register(
    commands: FromDishka[EngagementCommands], owner: int = Path(gt=0)
):
    return await commands.register(owner)


@router.patch("/{owner}", response_model=ReminderPreference)
@inject
async def preference(
    body: ReminderPreference,
    commands: FromDishka[EngagementCommands],
    owner: int = Path(gt=0),
):
    return await commands.preference(owner, body.enabled)
