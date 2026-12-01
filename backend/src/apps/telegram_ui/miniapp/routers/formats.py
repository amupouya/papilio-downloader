from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response
from papilio.api.responses.envelope import APIResponse

from src.apps.core.downloader.download.app.interfaces.formats import (
    IDownloadFormatInspection,
)
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.users.settings.app.helper.formats import SettingsFormat
from src.apps.core.users.settings.app.interfaces.settings import (
    IUserSettings,
    IUserSettingsReaderService,
)
from src.apps.core.users.settings.domain.dtos.preferences import (
    UserSettingsPatch,
)

from ..domain.dtos.requests import (
    MiniAppFormatInspectionRequest,
    MiniAppFormatPreferenceWrite,
)
from .dependencies.session import MiniAppUser, require_mini_app_user
from .schemas.formats import (
    MiniAppFormatOptionsOutput,
    MiniAppFormatPreferenceOutput,
)

router = APIRouter(
    prefix="/telegram/bots/{bot_id:int}/mini-app/formats",
    route_class=DishkaRoute,
)


@router.post(
    "/inspections",
    response_model=APIResponse[MiniAppFormatOptionsOutput, None],
    dependencies=[Depends(require_mini_app_user)],
)
async def post_inspection(
    data: MiniAppFormatInspectionRequest,
    formats: FromDishka[IDownloadFormatInspection],
) -> APIResponse[MiniAppFormatOptionsOutput, None]:
    """Inspect the available formats for one link in the composer."""
    found = await formats.inspect_text(data.text)
    return APIResponse[MiniAppFormatOptionsOutput, None].from_data(
        MiniAppFormatOptionsOutput.from_obj(found)
    )


@router.get(
    "/preference",
    response_model=APIResponse[MiniAppFormatPreferenceOutput, None],
)
async def get_preference(
    profile: MiniAppUser,
    response: Response,
    preferences: FromDishka[IUserSettingsReaderService],
) -> APIResponse[MiniAppFormatPreferenceOutput, None]:
    """Read the authorized profile's default format shared with Telegram."""
    selected = await preferences.read(profile.id)
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[MiniAppFormatPreferenceOutput, None].from_data(
        MiniAppFormatPreferenceOutput(
            output_format=SettingsFormat.resolve(selected),
            choices=tuple(OutputFormat),
        )
    )


@router.put(
    "/preference",
    response_model=APIResponse[MiniAppFormatPreferenceOutput, None],
)
async def put_preference(
    data: MiniAppFormatPreferenceWrite,
    profile: MiniAppUser,
    preferences: FromDishka[IUserSettings],
) -> APIResponse[MiniAppFormatPreferenceOutput, None]:
    """Save the authorized profile's default format shared with Telegram."""
    saved = await preferences.save(
        profile.id, UserSettingsPatch.from_output(data.output_format)
    )
    return APIResponse[MiniAppFormatPreferenceOutput, None].from_data(
        MiniAppFormatPreferenceOutput(
            output_format=SettingsFormat.resolve(saved),
            choices=tuple(OutputFormat),
        )
    )
