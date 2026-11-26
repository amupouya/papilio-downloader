from papilio.core import resources
from papilio.errors.exceptions import NotFoundException, UnAuthorizedException
from papilio.types.aliases import IdType
from pydantic import TypeAdapter

from src.apps.core.access.tokens.app.interfaces.services import ITokenService
from src.apps.core.access.tokens.domain.models.tokens import TokenIdentity
from src.apps.core.access.tokens.domain.results.issued import IssuedToken
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobStatus,
)


class ProcessAccess:
    audience = "downloader:process"
    subject = TypeAdapter(IdType)

    def __init__(
        self, tokens: ITokenService, jobs: IDownloadJobStatus
    ) -> None:
        self.tokens = tokens
        self.jobs = jobs

    async def issue(self, profile_id: int, download_id: int) -> IssuedToken:
        """Issue an expiring bearer grant for an existing owned job.

        Args:
            profile_id: Owner of the requested job.
            download_id: Only job the bearer can track.
        Returns:
            Signed credential and its absolute expiration.
        Raises:
            NotFoundException: The job does not belong to the profile.
        """
        if await self.jobs.state_owned(profile_id, download_id) is None:
            raise NotFoundException(
                message="Download job not found",
                message_code="download_job_not_found",
                entity="download_job",
                identifier="id",
                identifier_value=download_id,
            )
        token = await self.tokens.issue_access(
            TokenIdentity(
                subject=str(profile_id),
                audience=self.audience,
                claims={"download_id": str(download_id)},
            )
        )
        return token

    async def verify(self, download_id: int, token: str) -> int:
        """Return the verified owner of the requested job's bearer grant.

        Args:
            download_id: Job being tracked.
            token: Untrusted bearer credential for the progress audience.
        Returns:
            Verified profile identity.
        Raises:
            UnAuthorizedException: The grant is invalid or targets another job.
        """
        access = await self.tokens.verify_access(token, audience=self.audience)
        try:
            if access.identity.claims.get("download_id") != str(download_id):
                raise ValueError("Wrong download identity")
            profile_id = self.subject.validate_python(access.identity.subject)
        except ValueError as error:
            raise UnAuthorizedException(
                message="Invalid download process token",
                message_code=resources.INVALID_TOKEN,
            ) from error
        return profile_id
