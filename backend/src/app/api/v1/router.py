from fastapi import APIRouter, Depends

from app.api.v1.endpoints.catalogs import router as catalogs_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.products import router as products_router
from app.core.security import require_api_key

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(catalogs_router, dependencies=[Depends(require_api_key)])
api_router.include_router(products_router, dependencies=[Depends(require_api_key)])
