from celery import Celery
from celery.schedules import crontab

from forvix.core.config import get_settings
from forvix.core.logging import configure_logging
from forvix.modules.tasks.queue import get_celery_broker_url


def create_celery_app() -> Celery:
    settings = get_settings()
    configure_logging(settings)

    if settings.task.sync_interval_seconds > 0:
        sync_schedule = settings.task.sync_interval_seconds
    else:
        sync_schedule = crontab(minute=settings.task.heartbeat_minute)

    celery = Celery(
        "forvix",
        broker=get_celery_broker_url(),
        backend=get_celery_broker_url(),
        include=["forvix.modules.tasks.jobs"],
    )
    celery.conf.update(
        task_default_queue=settings.task.queue_name,
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        enable_utc=True,
        timezone="UTC",
        task_ignore_result=True,
        worker_hijack_root_logger=False,
        task_always_eager=settings.task.eager,
        task_eager_propagates=settings.task.eager,
        beat_schedule={
            "forvix-sync-active-connections": {
                "task": "forvix.tasks.sync_active_connections",
                "schedule": sync_schedule,
            }
        },
    )
    return celery


celery_app = create_celery_app()
