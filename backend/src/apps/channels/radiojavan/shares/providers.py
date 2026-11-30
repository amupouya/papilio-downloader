from dishka import Provider, Scope, provide

from src.apps.channels.radiojavan.shares.app.interfaces.links import (
    IRadioJavanShareLinks,
)
from src.apps.channels.radiojavan.shares.app.interfaces.reads import (
    IRadioJavanShares,
)
from src.apps.channels.radiojavan.shares.app.services.links import (
    RadioJavanShares,
)
from src.apps.channels.radiojavan.shares.infra.http.links import (
    RadioJavanShareLinks,
)


class RadioJavanSharesProvider(Provider):
    links = provide(
        RadioJavanShareLinks, provides=IRadioJavanShareLinks, scope=Scope.APP
    )
    queries = provide(
        RadioJavanShares, provides=IRadioJavanShares, scope=Scope.APP
    )
