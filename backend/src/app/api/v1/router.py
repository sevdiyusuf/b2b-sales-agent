from fastapi import APIRouter

from app.api.v1.endpoints.catalogs import router as catalogs_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.products import router as products_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(catalogs_router)
api_router.include_router(products_router)
