from src.apps.telegram.audience.memberships.domain.results.access import (
    PromotionMembership,
)
from src.apps.telegram_ui.miniapp.routers.schemas.records import (
    MiniAppMembershipOutput,
    MiniAppPromotionOutput,
)


class MembershipMapper:
    @staticmethod
    def output(result: PromotionMembership) -> MiniAppMembershipOutput:
        """Map the shared gate to join links and banners for the Mini App."""
        return MiniAppMembershipOutput(
            allowed=result.allowed,
            missing=tuple(
                MiniAppPromotionOutput(
                    title=channel.title,
                    url=f"https://t.me/{channel.username}",
                    banner_url=channel.banner_url,
                )
                for channel in result.missing
            ),
            unavailable=result.unavailable,
        )
