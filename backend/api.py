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

# Pydantic
from pydantic_settings import BaseSettings

# Application Support
from contextlib import asynccontextmanager

# Utility modules
import yaml
from pathlib import Path

# Internal Modules
from backend.routes import MasterRouter


class ApplicationConfig(BaseSettings):
	"""Application Configuration

	Manages all configuration for the application.
	Application is loaded by default from a config.yml located within the backend directory.
	Any environmental variables, such as those injected by Infisical, will override config.


	Attributes:
		GEMINI_API_KEY (str): API key for Gemini API. Injected by Infisical.
	"""
	
	# Injected at runtime by Infisical
	GEMINI_API_KEY: str

	@classmethod
	def load(cls, path: Path = Path("config.yml")) -> "ApplicationConfig":
		static_data = yaml.safe_load(path.read_text()) if path.exists() else {}
		return cls(**static_data)

class Backend:
	"""Backend Application

	Maintains the API and all associated routes, middleware, and configuration.
	"""

	def __init__(self, config: ApplicationConfig):
		"""Initialize Backend

		Launches the FastAPI application using provided configuration.

		Args:
			config (ApplicationConfig): ApplicationConfig object containing all configuration for the application.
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

		# Setup router for all routes
		self.app.include_router(MasterRouter().router)

	@asynccontextmanager
	async def lifespan(self, app: FastAPI):

		# Initialize DB / RAG engine on self and app.state
		yield
		# Teardown

	