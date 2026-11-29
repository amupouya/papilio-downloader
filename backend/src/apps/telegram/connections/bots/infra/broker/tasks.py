from papilio_tasks.apps.schedulers import Task

observe_bots = Task[[int], int](name="telegram.bots.observe.v1")
