from dishka import Has, Provider, Scope, provide

from src.apps.channels.pinterest.search.app.interfaces.queries import (
    IPinterestSearch,
)
from src.apps.channels.soundcloud.search.app.interfaces.queries import (
    ISoundCloudSearch,
)
from src.apps.channels.youtube.search.app.interfaces.queries import (
    IYouTubeSearch,
)
from src.apps.telegram_ui.interaction.app.interfaces.views import (
    ITelegramHome,
    ITelegramSearch,
)
from src.apps.telegram_ui.interaction.app.queries.disabled_search import (
    DisabledTelegramSearch,
)
from src.apps.telegram_ui.interaction.app.queries.home import TelegramHome
from src.apps.telegram_ui.interaction.infra.channels.search import (
    TelegramChannelSearch,
)


class TelegramInteractionProvider(Provider):
    scope = Scope.REQUEST
    channel_search = (
        Has(IYouTubeSearch) & Has(ISoundCloudSearch) & Has(IPinterestSearch)
    )

    home = provide(TelegramHome, provides=ITelegramHome)
    search = provide(
        TelegramChannelSearch,
        provides=ITelegramSearch,
        scope=Scope.APP,
        when=channel_search,
    )
    disabled_search = provide(
        DisabledTelegramSearch,
        provides=ITelegramSearch,
        scope=Scope.APP,
        when=~channel_search,
    )
