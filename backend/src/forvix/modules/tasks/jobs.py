import asyncio
from uuid import UUID

import structlog

from forvix.db.session import get_session_factory
from forvix.modules.tasks.celery_app import celery_app
from forvix.modules.tasks.queue import create_redis_client
from forvix.modules.tasks.runtime import AutomatedReplyRuntime

logger = structlog.get_logger(__name__)


async def _run_with_runtime(callback):
    redis = create_redis_client()
    session_factory = get_session_factory()
    try:
        async with session_factory() as session:
            runtime = AutomatedReplyRuntime(session, redis=redis)
            return await callback(runtime)
    finally:
        await redis.aclose()


@celery_app.task(name="forvix.tasks.ping")  # type: ignore[untyped-decorator]
def ping() -> str:
    return "pong"


@celery_app.task(name="forvix.tasks.sync_active_connections")  # type: ignore[untyped-decorator]
def sync_active_connections() -> list[str]:
    logger.info("sync_active_connections_started")
    created_message_ids = asyncio.run(
        _run_with_runtime(lambda runtime: runtime.sync_active_connections())
    )
    logger.info("sync_active_connections_completed", created_messages=len(created_message_ids))
    return [str(message_id) for message_id in created_message_ids]


@celery_app.task(name="forvix.tasks.generate_reply_for_job")  # type: ignore[untyped-decorator]
def generate_reply_for_job(reply_job_id: str) -> str:
    logger.info("generate_reply_for_job_started", reply_job_id=reply_job_id)
    reply_job = asyncio.run(
        _run_with_runtime(lambda runtime: runtime.generate_reply(UUID(reply_job_id)))
    )
    logger.info(
        "generate_reply_for_job_completed",
        reply_job_id=reply_job_id,
        status=reply_job.status,
    )
    if reply_job.status == "sending":
        send_reply_for_job.delay(reply_job_id)
        logger.info("dispatched_send_reply", reply_job_id=reply_job_id)
    return reply_job.status


@celery_app.task(name="forvix.tasks.send_reply_for_job")  # type: ignore[untyped-decorator]
def send_reply_for_job(reply_job_id: str) -> str:
    logger.info("send_reply_for_job_started", reply_job_id=reply_job_id)
    reply_job = asyncio.run(
        _run_with_runtime(lambda runtime: runtime.send_reply(UUID(reply_job_id)))
    )
    logger.info("send_reply_for_job_completed", reply_job_id=reply_job_id, status=reply_job.status)
    return reply_job.status


@celery_app.task(name="forvix.tasks.retry_reply_delivery")  # type: ignore[untyped-decorator]
def retry_reply_delivery(reply_job_id: str) -> str:
    logger.info("retry_reply_delivery_started", reply_job_id=reply_job_id)
    reply_job = asyncio.run(
        _run_with_runtime(lambda runtime: runtime.retry_reply_delivery(UUID(reply_job_id)))
    )
    logger.info(
        "retry_reply_delivery_completed",
        reply_job_id=reply_job_id,
        status=reply_job.status,
    )
    return reply_job.status
