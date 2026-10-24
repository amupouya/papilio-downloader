from dishka import Provider, Scope, provide

from src.modules.engagement.app.commands import EngagementCommands
from src.modules.engagement.app.runner import ReminderRunner
from src.modules.engagement.infra.gateway import ReminderGateway
from src.modules.engagement.infra.mysql import (
    AudienceRepository,
    CampaignRepository,
    EngagementStore,
    ReminderRepository,
)
from src.modules.engagement.interfaces import (
    IEngagementStore,
    IReminderGateway,
)
from src.modules.engagement.tasks.schedulers import (
    PlanReminders,
    SendReminders,
)


class EngagementProvider(Provider):
    scope = Scope.REQUEST
    audience = provide(AudienceRepository)
    campaigns = provide(CampaignRepository)
    deliveries = provide(ReminderRepository)
    store = provide(EngagementStore, provides=IEngagementStore)
    commands = provide(EngagementCommands)
    gateway = provide(
        ReminderGateway, provides=IReminderGateway, scope=Scope.APP
    )
    runner = provide(ReminderRunner, scope=Scope.APP)
    plan = provide(PlanReminders)
    send = provide(SendReminders)
