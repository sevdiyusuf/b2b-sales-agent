import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_request_id
from app.core.config import Settings, get_settings
from app.infrastructure.database.session import get_database_session
from app.schemas.common import ApiResponse, ResponseMeta
from app.schemas.health import LivenessData, ReadinessData

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["health"])

SettingsDependency = Annotated[Settings, Depends(get_settings)]
DatabaseSessionDependency = Annotated[
    AsyncSession,
    Depends(get_database_session),
]
RequestIdDependency = Annotated[str, Depends(get_request_id)]


@router.get(
    "/live",
    response_model=ApiResponse[LivenessData],
    summary="Check application liveness",
)
async def liveness(
    settings: SettingsDependency,
    request_id: RequestIdDependency,
) -> ApiResponse[LivenessData]:
    return ApiResponse[LivenessData](
        data=LivenessData(
            status="ok",
            service=settings.app_name,
            version=settings.app_version,
            environment=settings.app_env,
        ),
        meta=ResponseMeta(request_id=request_id),
    )


@router.get(
    "/ready",
    response_model=ApiResponse[ReadinessData],
    summary="Check application readiness",
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "description": "A required dependency is unavailable."
        }
    },
)
async def readiness(
    request: Request,
    session: DatabaseSessionDependency,
) -> ApiResponse[ReadinessData] | JSONResponse:
    request_id = get_request_id(request)

    try:
        result = await session.execute(
            text(
                """
                SELECT
                    current_database() AS database_name,
                    current_user AS database_user
                """
            )
        )
        row = result.one()

        return ApiResponse[ReadinessData](
            data=ReadinessData(
                status="ready",
                database="reachable",
                message=(
                    f"Connected to database '{row.database_name}' as user '{row.database_user}'."
                ),
            ),
            meta=ResponseMeta(request_id=request_id),
        )
    except (SQLAlchemyError, OSError) as exception:
        logger.warning(
            "readiness_check_failed",
            exc_info=exception,
            extra={
                "request_id": request_id,
                "exception_type": type(exception).__name__,
            },
        )

        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "data": {
                    "status": "not_ready",
                    "database": "unreachable",
                    "message": "PostgreSQL connection failed.",
                },
                "meta": {
                    "request_id": request_id,
                },
            },
        )
