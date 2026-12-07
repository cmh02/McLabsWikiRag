import os
from typing import Annotated
from secrets import compare_digest
from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader

async def requireApiKey(
	api_key: Annotated[str | None, Depends(APIKeyHeader(name="Authorization", auto_error=False))],
) -> None:
	"""Require a valid API key for a protected route.

	Args:
		api_key: Raw value of the Authorization header, without a Bearer
			prefix. FastAPI supplies None when the header is absent.

	Raises:
		HTTPException: 503 if API_TOKEN is unset or blank, or 401 if the
			provided key is missing, blank, or does not match API_TOKEN.
	"""
	expected_key: str | None = os.getenv("API_TOKEN")
	if not expected_key or not expected_key.strip():
		raise HTTPException(
			status_code=503,
			detail="API authentication is currently unavailable !")
	if not api_key or not api_key.strip():
		raise HTTPException(
			status_code=401,
			detail="Missing API authentication !"
		)
	if not compare_digest(api_key.encode(), expected_key.encode()):
		raise HTTPException(
			status_code=401,
			detail="Invalid API authentication !",
			headers={"WWW-Authenticate": "Basic"},
		)
