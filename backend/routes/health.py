"""
MC-Labs Backend - Routes - Health Check Router
Author: @cmh02

Provides a router for all routes concerning backend health checks.
"""

# Router definition
from fastapi import APIRouter
router = APIRouter(prefix="/health")

@router.get("/check")
async def healthCheck():
    """Report whether the API is responding, without probing dependencies.

    Returns:
        A status payload with the value "ok".
    """
    return {"status": "ok"}
