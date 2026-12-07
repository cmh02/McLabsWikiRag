from fastapi import APIRouter

from . import health_check, rag

router = APIRouter(prefix="/api")
router.include_router(health_check.router)
router.include_router(rag.router)
