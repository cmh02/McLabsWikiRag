from fastapi import APIRouter

router = APIRouter()


@router.get("/health_check")
async def healthCheck():
    """Report whether the API is responding, without probing dependencies.

    Returns:
        A status payload with the value "ok".
    """
    return {"status": "ok"}
