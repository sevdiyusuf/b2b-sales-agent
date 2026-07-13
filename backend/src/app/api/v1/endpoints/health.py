from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.infrastructure.database.session import get_database_session
from app.schemas.health import (
    ApplicationHealthResponse,
    DatabaseHealthResponse,
)

router = APIRouter(prefix="/health", tags=["health"])


@router.get(
    "",
    response_model=ApplicationHealthResponse,
    summary="Check application health",
)
async def application_health(
    settings: Settings = Depends(get_settings),
) -> ApplicationHealthResponse:
    return ApplicationHealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
    )


@router.get(
    "/database",
    response_model=DatabaseHealthResponse,
    summary="Check PostgreSQL connectivity",
)
async def database_health(
    session: AsyncSession = Depends(get_database_session),
) -> DatabaseHealthResponse:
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

        return DatabaseHealthResponse(
            status="ok",
            database="reachable",
            message=(f"Connected to database '{row.database_name}' as user '{row.database_user}'."),
        )
    except SQLAlchemyError:
        return DatabaseHealthResponse(
            status="error",
            database="unreachable",
            message="PostgreSQL connection failed.",
        )
