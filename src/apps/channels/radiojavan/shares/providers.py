from dishka import Provider, Scope, provide

from src.apps.channels.radiojavan.shares.app.interfaces.queries import (
    IRadioJavanShares,
)
from src.apps.channels.radiojavan.shares.app.queries.links import (
    RadioJavanShares,
)


class RadioJavanSharesProvider(Provider):
    queries = provide(
        RadioJavanShares, provides=IRadioJavanShares, scope=Scope.APP
    )
