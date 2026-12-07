"""
MC-Labs Backend - Routes - Health Check Router
Author: @cmh02

Provides a router for all routes concerning backend health checks.
"""

from fastapi import APIRouter, Request

class HealthRouter:
	"""Backend Health Router
	
	Router exposing liveness endpoints for the backend service.
	"""

	def __init__(self) -> None:
		
		self.router = APIRouter(prefix="/health", tags=["health"])
		self._registerRoutes()

	def _registerRoutes(self) -> None:

		self.router.add_api_route(
			"/check",
			self.healthCheck,
			methods=["GET"],
		)

	async def healthCheck(self, request: Request) -> dict[str, str]:
		"""Report whether the API is responding, without probing dependencies.

		Returns:
			A status payload with the value "ok".
		"""
		return {"status": "ok"}