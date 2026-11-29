from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Response
from papilio.api.responses.envelope import APIResponse
from papilio.errors.exceptions import (
    ConflictException,
    NotFoundException,
    ValidationException,
)
from papilio.types.aliases import IdType

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
)
from src.apps.core.downloader.handler.domain.errors import job_not_found
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.process.app.interfaces.queries import (
    IProcessQueries,
)
from src.apps.core.downloader.process.routers.schemas.progress import (
    PublicProcessOutput,
)
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramRequests,
)
from src.apps.telegram_ui.deliveries.domain.requests import DeliveryRequestKey
from src.apps.telegram_ui.miniapp.domain.dtos.requests import (
    MiniAppDownloadRequest,
)
from src.apps.telegram_ui.miniapp.routers.dependencies.session import (
    MiniAppUser,
)
from src.apps.telegram_ui.miniapp.routers.mappers.membership import (
    MembershipMapper,
)
from src.apps.telegram_ui.miniapp.routers.schemas.records import (
    MiniAppAdmissionOutput,
    MiniAppDeliveryOutput,
)

router = APIRouter(
    prefix="/telegram/bots/{bot_id:int}/mini-app/downloads",
    route_class=DishkaRoute,
)


@router.post(
    "",
    status_code=202,
    response_model=APIResponse[MiniAppAdmissionOutput, None],
    responses={403: {"model": APIResponse[MiniAppAdmissionOutput, None]}},
)
async def post_download(
    bot_id: IdType,
    data: MiniAppDownloadRequest,
    profile: MiniAppUser,
    response: Response,
    requests: FromDishka[ITelegramRequests],
) -> APIResponse[MiniAppAdmissionOutput, None]:
    """Accept links once per client key after the shared membership check."""
    try:
        submitted = await requests.submit(
            bot_id,
            profile,
            DeliveryRequestKey("mini_app", data.request_id),
            data.text,
            output_format=data.output_format,
        )
    except LinkError as error:
        raise ValidationException(
            message="Some links could not be read",
            message_code=str(error),
            loc=["text"],
        ) from None
    if (membership := submitted.membership) is not None:
        response.status_code = 403
        result = APIResponse[MiniAppAdmissionOutput, None](
            success=False,
            message_code="mini_app_membership_required",
            data=MiniAppAdmissionOutput(
                membership=MembershipMapper.output(membership)
            ),
        )
    else:
        admission = submitted.admission
        if admission is None:
            raise RuntimeError("Mini App request has no admission outcome")
        result = APIResponse[MiniAppAdmissionOutput, None].from_data(
            MiniAppAdmissionOutput.from_obj(admission)
        )
    return result


@router.get(
    "/{id:int}", response_model=APIResponse[MiniAppDeliveryOutput, None]
)
async def get_download(
    bot_id: IdType,
    id: IdType,
    profile: MiniAppUser,
    response: Response,
    requests: FromDishka[ITelegramRequests],
) -> APIResponse[MiniAppDeliveryOutput, None]:
    """Read only the current user's delivery under this bot."""
    status = await requests.check(bot_id, profile.id, id)
    if status is None:
        raise NotFoundException(
            message="Telegram download request not found",
            message_code="telegram_delivery_not_found",
            entity="telegram_delivery",
            identifier="id",
            identifier_value=id,
        )
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[MiniAppDeliveryOutput, None].from_data(
        MiniAppDeliveryOutput.from_obj(status)
    )


@router.get(
    "/{id:int}/jobs/{job_id:int}/process",
    response_model=APIResponse[PublicProcessOutput, None],
)
async def get_progress(
    bot_id: IdType,
    id: IdType,
    job_id: IdType,
    profile: MiniAppUser,
    response: Response,
    requests: FromDishka[ITelegramRequests],
    process: FromDishka[IProcessQueries],
) -> APIResponse[PublicProcessOutput, None]:
    """Read progress and ETA only for a job attached to this user's request."""
    owns = await requests.owns_job(bot_id, profile.id, id, job_id)
    if not owns:
        raise job_not_found(job_id)
    progress = await process.public(profile.id, job_id)
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[PublicProcessOutput, None].from_data(
        PublicProcessOutput.from_obj(progress)
    )


@router.delete(
    "/{id:int}/jobs/{job_id:int}", status_code=204, response_class=Response
)
async def delete_job(
    bot_id: IdType,
    id: IdType,
    job_id: IdType,
    profile: MiniAppUser,
    requests: FromDishka[ITelegramRequests],
    jobs: FromDishka[IDownloadJobAdmission],
) -> None:
    """Cancel a waiting job only under its authenticated bot and delivery."""
    owns = await requests.owns_job(bot_id, profile.id, id, job_id)
    if not owns:
        raise job_not_found(job_id)
    if not await jobs.cancel_ready(profile.id, job_id):
        raise ConflictException(
            message="Download job is no longer ready",
            message_code="download_job_not_ready",
            unique_dict={"id": job_id},
        )
