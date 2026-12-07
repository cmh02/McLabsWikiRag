from fastapi import APIRouter, Depends

from ...network.authorization import requireApiKey
from . import server_status

router = APIRouter(prefix="/rag", dependencies=[Depends(requireApiKey)])
router.include_router(server_status.router)
