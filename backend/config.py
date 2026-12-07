"""
MC-Labs Backend - Application - Configuration
Author: @cmh02

Handles all configuration for the backend application.
"""

import yaml
from pathlib import Path
from pydantic_settings import BaseSettings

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