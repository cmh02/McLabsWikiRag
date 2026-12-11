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

# Individual Routes
from .health import HealthRouter
from .cache import CacheRouter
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
		)
		self.router.include_router(HealthRouter().router)
		self.router.include_router(CacheRouter().router)
		self.router.include_router(RAGRouter().router)
		self.router.include_router(MinecraftStatusRouter().router)
