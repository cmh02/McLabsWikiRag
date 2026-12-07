from fastapi import APIRouter

router = APIRouter()


@router.get("/health_check")
async def healthCheck():
    return {"status": "ok"}
