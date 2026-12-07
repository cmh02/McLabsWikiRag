import os
from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader

async def requireApiKey(
	api_key: Annotated[str | None, Depends(APIKeyHeader(name="Authorization", auto_error=False))],
) -> None:
	expected_key: str | None = os.getenv("API_TOKEN")
	if not expected_key or not expected_key.strip():
		raise HTTPException(
			status_code=503,
			detail="API authentication is currently unavailable !")
	if not api_key or not api_key.strip():
		raise HTTPException(
			status_code=401,
			detail="Missing API authentication! !"
		)
	if not compare_digest(api_key.encode(), expected_key.encode()):
		raise HTTPException(
			status_code=401,
			detail="Invalid API authentication! !"
		)
