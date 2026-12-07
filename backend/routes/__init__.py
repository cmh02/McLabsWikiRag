"""
MC-Labs Backend - Routes - Master Router
Author: @cmh02

Provides a centralized router for all defined routes.
"""

# Import each route module to combine routers
from . import health, rag, server_status

# Create a single router that includes all the individual route routers
from fastapi import APIRouter
router = APIRouter(prefix="/api")
router.include_router(health.router)
router.include_router(rag.router)
router.include_router(server_status.router)
