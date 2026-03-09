from uuid import uuid4

from forvix.modules.tasks.jobs import (
    generate_reply_for_job,
    ping,
    retry_reply_delivery,
    send_reply_for_job,
    sync_active_connections,
)


def test_ping_job_returns_pong() -> None:
    result = ping()
    assert result == "pong"


def test_sync_active_connections_returns_ids(monkeypatch) -> None:
    async def fake_run_with_runtime(callback):
        return [uuid4()]

    monkeypatch.setattr(
        "forvix.modules.tasks.jobs._run_with_runtime",
        fake_run_with_runtime,
    )

    result = sync_active_connections()

    assert len(result) == 1


def test_generate_reply_for_job_returns_status(monkeypatch) -> None:
    class Job:
        status = "sending"

    async def fake_run_with_runtime(callback):
        return Job()

    monkeypatch.setattr(
        "forvix.modules.tasks.jobs._run_with_runtime",
        fake_run_with_runtime,
    )

    result = generate_reply_for_job(str(uuid4()))

    assert result == "sending"


def test_send_reply_for_job_returns_status(monkeypatch) -> None:
    class Job:
        status = "sent"

    async def fake_run_with_runtime(callback):
        return Job()

    monkeypatch.setattr(
        "forvix.modules.tasks.jobs._run_with_runtime",
        fake_run_with_runtime,
    )

    result = send_reply_for_job(str(uuid4()))

    assert result == "sent"


def test_retry_reply_delivery_returns_status(monkeypatch) -> None:
    class Job:
        status = "sent"

    async def fake_run_with_runtime(callback):
        return Job()

    monkeypatch.setattr(
        "forvix.modules.tasks.jobs._run_with_runtime",
        fake_run_with_runtime,
    )

    result = retry_reply_delivery(str(uuid4()))

    assert result == "sent"
