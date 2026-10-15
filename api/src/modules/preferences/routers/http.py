from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends, Path

from downloader_contracts.preferences import (
    PreferenceModeUpdate,
    PreferenceQualityUpdate,
    PreferenceUpdate,
    PreferenceView,
)
from src.config.security import authenticated
from src.modules.preferences.app.interfaces import IUserPreferences

router = APIRouter(
    prefix="/internal/preferences", dependencies=[Depends(authenticated)]
)


@router.get("/{owner}", response_model=PreferenceView)
@inject
async def get(
    preferences: FromDishka[IUserPreferences], owner: int = Path(gt=0)
):
    result = await preferences.get(owner)
    return result


@router.put("/{owner}", response_model=PreferenceView)
@inject
async def set(
    body: PreferenceUpdate,
    preferences: FromDishka[IUserPreferences],
    owner: int = Path(gt=0),
):
    result = await preferences.set(owner, body)
    return result


@router.patch("/{owner}/mode", response_model=PreferenceView)
@inject
async def set_mode(
    body: PreferenceModeUpdate,
    preferences: FromDishka[IUserPreferences],
    owner: int = Path(gt=0),
):
    result = await preferences.set_mode(owner, body)
    return result


@router.patch("/{owner}/quality", response_model=PreferenceView)
@inject
async def set_quality(
    body: PreferenceQualityUpdate,
    preferences: FromDishka[IUserPreferences],
    owner: int = Path(gt=0),
):
    result = await preferences.set_quality(owner, body)
    return result
