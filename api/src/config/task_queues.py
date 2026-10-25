"""Namespace native queues using Papilio discovery and routing."""

from dataclasses import replace

from papilio_tasks.apps.schedulers.backends.rabbit import RabbitQueue
from papilio_tasks.apps.schedulers.registry.rabbit import RabbitRegistrar


class NamespacedRabbitRegistrar(RabbitRegistrar):
    def __init__(self, broker, prefix: str, separate: bool):
        super().__init__(broker)
        self.prefix, self.separate = prefix, separate
        self.destinations = {
            "background": prefix + ":background" if separate else prefix
        }

    def include(self, cls, *, name=None, labels=None, queue=None):
        declared = queue or cls.queue
        lane = declared.name if declared is not None else "background"
        destination = (
            self.prefix + ":" + lane if self.separate else self.prefix
        )
        target = replace(
            declared or RabbitQueue(), name=destination, routing_key=None
        )
        self.destinations[lane] = destination
        task = super().include(cls, name=name, labels=labels, queue=target)
        return task
