"""
MC-Labs Backend - Application
Author: @cmh02

Main application entry point for the backend.
Initializes FastAPI with configuration and handles any state concerns.
"""

# FastAPI Dependencies
from fastapi import FastAPI
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler

# Application Support
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator
import logging

# Internal Modules
from .auth import ApiKeyMiddleware, loadApiTokenDigest
from .config import ApplicationConfig
from .log_setup import backendLogging
from .routes import MasterRouter

logger = logging.getLogger(__name__)


class Backend:
	"""Backend Application

	Maintains the API and all associated routes, middleware, and configuration.
	"""

	def __init__(self, config: ApplicationConfig, *, token_digest: bytes):
		"""Initialize Backend

		Launches the FastAPI application using provided configuration.

		Args:
			config (ApplicationConfig): ApplicationConfig object containing all configuration for the application.
			token_digest (bytes): Digest of the environment-provided API token. Must be passed as keyword argument.
		"""

		# Store config for reusability throughout lifetime
		self.config = config

		# Initialize application without any public docs
		self.app = FastAPI(lifespan=self.lifespan, openapi_url=None)

		# Setup per-IP rate limiting
		self.app.add_middleware(SlowAPIMiddleware)
		self.app.state.limiter = Limiter(
			key_func=get_remote_address,
			default_limits=["60/minute"],
			key_style="endpoint",
			headers_enabled=True,
		)
		self.app.exception_handler(RateLimitExceeded)(_rate_limit_exceeded_handler)

		# Starlette runs the last registered middleware first.
		self.app.add_middleware(ApiKeyMiddleware, token_digest=token_digest)

		# Setup router for all routes
		self.app.include_router(MasterRouter().router)

	@asynccontextmanager
	async def lifespan(self, app: FastAPI) -> AsyncGenerator[None, None]:
		"""Run Application Lifespan

		Args:
		    app (FastAPI): Application whose lifespan is running.

		Yields:
		    None: Control while the application is serving requests.
		"""
		async with backendLogging(self.config.logging):
			logger.info("Backend online", extra={"event": "backend.online"})
			try:
				yield
			finally:
				logger.info("Backend offline", extra={"event": "backend.offline"})


def createApp() -> FastAPI:
	"""Create Backend Application

	Returns:
	    FastAPI: The configured application for Uvicorn to serve.
	"""
	token_digest = loadApiTokenDigest()
	return Backend(ApplicationConfig.load(), token_digest=token_digest).app
