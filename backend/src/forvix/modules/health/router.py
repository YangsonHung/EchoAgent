from fastapi import APIRouter, HTTPException, Request, status

from forvix.common.schemas import HealthResponse, ReadinessChecks, ReadinessResponse
from forvix.db.session import check_database

router = APIRouter()


@router.get("/live", response_model=HealthResponse)
async def live() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/ready", response_model=ReadinessResponse)
async def ready(request: Request) -> ReadinessResponse:
    database_status = "ok"
    redis_status = "ok"

    try:
        await check_database()
    except Exception:
        database_status = "error"

    redis_client = getattr(request.app.state, "redis", None)
    if redis_client is None:
        redis_status = "error"
    else:
        try:
            await redis_client.ping()
        except Exception:
            redis_status = "error"

    response = ReadinessResponse(
        status="ok" if database_status == "ok" and redis_status == "ok" else "degraded",
        checks=ReadinessChecks(database=database_status, redis=redis_status),
    )
    if response.status != "ok":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=response.model_dump(),
        )
    return response
