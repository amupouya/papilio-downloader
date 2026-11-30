from papilio.errors.exceptions import ForbiddenException
from papilio.infra.db.tools.decorators import transactional
from papilio.types.aliases import IdType
from pydantic import SecretStr, TypeAdapter

from src.apps.core.access.tokens.app.interfaces.services import ITokenService
from src.apps.core.access.tokens.domain.models.issued import IssuedToken
from src.apps.core.access.tokens.domain.models.tokens import TokenIdentity
from src.apps.core.users.profiles.app.interfaces.reads import IUserProfiles
from src.apps.core.users.profiles.domain.models.db import UserProfileModel
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.apps.telegram_ui.miniapp.app.interfaces.sessions import IMiniAppProof
from src.apps.telegram_ui.miniapp.domain.errors import invalid_mini_app_session


class MiniAppSessions:
    audience = "telegram:mini-app"
    subject = TypeAdapter(IdType)

    def __init__(
        self,
        bots: ITelegramBots,
        profiles: IUserProfiles,
        tokens: ITokenService,
        proof: IMiniAppProof,
    ) -> None:
        self.bots = bots
        self.profiles = profiles
        self.tokens = tokens
        self.proof = proof

    @transactional
    async def issue(self, bot_id: int, init_data: SecretStr) -> IssuedToken:
        """Exchange a fresh Telegram proof for a bot-bound access token.

        Args:
            bot_id: The registered bot from which the app was launched.
            init_data: Original signed data from Telegram.
        Returns:
            A scoped bearer credential and its configured expiration.
        Raises:
            ForbiddenException: The user has not started the downloader bot.
        """
        access = await self.bots.access(bot_id)
        user_id = self.proof.verify(access.token, init_data)
        profile = await self.profiles.find_by_telegram_id(user_id)
        if profile is None or profile.last_started_at is None:
            raise ForbiddenException(
                message="Start the Telegram bot before opening its Mini App",
                message_code="mini_app_start_required",
            )
        token = await self.tokens.issue_access(
            TokenIdentity(
                subject=str(profile.id),
                audience=self.audience,
                claims={"bot_id": bot_id},
            )
        )
        return token

    @transactional
    async def verify(self, bot_id: int, bearer: str) -> UserProfileModel:
        """Resolve the authenticated user under the bot named by this route.

        Args:
            bot_id: Bot selected by the URL.
            bearer: Access credential supplied by the Mini App.
        Returns:
            The existing profile referenced by the signed token.
        Raises:
            UnAuthorizedException: The bot or profile is invalid.
        """
        verified = await self.tokens.verify_access(
            bearer, audience=self.audience
        )
        if verified.identity.claims.get("bot_id") != bot_id:
            raise invalid_mini_app_session()
        profile_id = self.subject.validate_python(verified.identity.subject)
        profile = await self.profiles.find_by_id(profile_id)
        if profile is None:
            raise invalid_mini_app_session()
        return profile
