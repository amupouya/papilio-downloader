from papilio_tasks.apps.schedulers import Task

deliver_files = Task[[int], int](name="telegram.deliveries.send.v1")
