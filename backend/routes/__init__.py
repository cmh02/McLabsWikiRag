"""
MC-Labs Backend - Routes - Master Router
Author: @cmh02

Provides a centralized router for all defined routes.
All individual routes should provide a router object in a file for the module alongside
this file. The router should then be imported and registered here to be provided to
the API. All routers 
"""

# Dependencies
from fastapi import APIRouter

import os
from typing import Annotated
from secrets import compare_digest
from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader


# Individual Routes
from .health import HealthRouter
from .rag import RAGRouter
from .mcstatus import MinecraftStatusRouter

class MasterRouter:
	"""Master Router
	
	Combines all individual route routers into a single router for the backend service.
	Keeps references to all individual routers for any future needs.
	"""

	def __init__(self) -> None:
		"""Initialize Master Router

		Initializes the master router and registers all individual route routers.
		"""
		self.router = APIRouter(
			prefix = "/api",
			tags = ["API"],
			dependencies = [Depends(self.requireApiKey)]
		)
		self.router.include_router(HealthRouter().router)
		self.router.include_router(RAGRouter().router)
		self.router.include_router(MinecraftStatusRouter().router)

	async def requireApiKey(
		api_key: Annotated[str | None, Depends(APIKeyHeader(name="Authorization", auto_error=False))],
	) -> None:
		"""API Authentication Check

		Dependency on all routes. Requires Authorization heade to be present
		and match the API key.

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