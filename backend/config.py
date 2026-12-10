"""
MC-Labs Backend - Application - Configuration
Author: @cmh02

Handles all configuration for the backend application.
"""

import yaml
from pathlib import Path
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict, PydanticBaseSettingsSource, YamlConfigSettingsSource

class FrozenSection(BaseModel):
	"""Frozen Configuration Section

	Provides a reusable base class for read-only configuration sections.
	"""
	model_config = ConfigDict(frozen=True)

class MongoConfiguration(FrozenSection):
	"""MongoDB Configuration

	Configuration for connecting to MongoDB.
	"""
	connection_string: str
	database_name: str

class EmbeddingsConfiguration(FrozenSection):
	"""Gemini model settings for online embeddings."""

	model_name: str
	task_type: str
	output_dimensions: int

class GenerationConfiguration(FrozenSection):
	"""Gemini model settings for answer generation."""

	model_name: str = "gemini-3.5-flash-lite"
	temperature: float | None = Field(default=None, ge=0, le=2)
	max_output_tokens: int | None = Field(default=1024, gt=0)

class RagConfiguration(FrozenSection):
	"""RAG Configuration

	Configuration for the Retrieval-Augmented Generation (RAG) system.
	"""
	embeddings_cache: EmbeddingsConfiguration
	embeddings_corpus: EmbeddingsConfiguration
	semantic_cache_database_path: Path = Path("cache.db")
	semantic_cache_confidence_threshold: float
	corpus_database_path: Path = Path("corpus.db")
	retrieval_top_k: int
	retrieval_confidence_threshold: float
	generation: GenerationConfiguration = Field(default_factory=GenerationConfiguration)
	api_key: SecretStr

	@model_validator(mode="before")
	@classmethod
	def _nestLegacyModelSettings(cls, values: Any) -> Any:
		"""Nest Legacy Model Settings

		Args:
		    values (Any): Raw RAG configuration before validation.

		Returns:
		    Any: Configuration with legacy model settings mapped to nested sections.
		"""
		if not isinstance(values, dict):
			return values

		legacyKeys = {
			"embedding_model_name": "model_name",
			"embedding_model_task_type": "task_type",
			"embedding_model_output_dimensions": "output_dimensions",
		}
		legacy = {new: values[old] for old, new in legacyKeys.items() if old in values}
		settings = dict(values)
		oldEmbeddings = values.get("embeddings", {})
		if isinstance(oldEmbeddings, EmbeddingsConfiguration):
			oldEmbeddings = oldEmbeddings.model_dump()
		if isinstance(oldEmbeddings, dict) and (legacy or oldEmbeddings):
			cache = {**legacy, **oldEmbeddings}
			settings.setdefault("embeddings_cache", cache)
			settings.setdefault("embeddings_corpus", {
				**cache, "task_type": values.get("corpus_embedding_task_type", "RETRIEVAL_QUERY"),
			})
		if "generative_model_name" in values:
			settings.setdefault("generation", {"model_name": values["generative_model_name"]})
		return settings

class ApplicationConfig(BaseSettings):
	"""Application Configuration

	Manages all configuration for the application.
	Application is loaded by default from a config.yml located within the backend directory.
	Any environmental variables, such as those injected by Infisical, will override config.


	Attributes:
		GEMINI_API_KEY (str): API key for Gemini API. Injected by Infisical.
	"""
	model_config = SettingsConfigDict(

		# Specifies the config file location
		yaml_file="config.yml",

		# Delimiter for nesting so infiscal can inject nested values
		env_nested_delimiter="__",

		# Prevent partial updates from overwriting entire nested models
		nested_model_default_partial_update=True,
	)

	mongo: MongoConfiguration
	rag: RagConfiguration
	discord_log_webhook_url: SecretStr | None = None

	@classmethod
	def load(cls, path: Path = Path("config.yml")) -> "ApplicationConfig":
		"""Load Configuration from File

		Loads the application configuration from a YAML file.

		Args:
			path (Path): Path to the YAML configuration file. Defaults to "config.yml".
		"""
		static_data = yaml.safe_load(path.read_text()) if path.exists() else {}
		return cls(**static_data)

	@classmethod
	def settings_customise_sources(
		cls,
		settings_cls: type[BaseSettings],
		init_settings: PydanticBaseSettingsSource,
		env_settings: PydanticBaseSettingsSource,
		dotenv_settings: PydanticBaseSettingsSource,
		file_secret_settings: PydanticBaseSettingsSource,
	) -> tuple[PydanticBaseSettingsSource, ...]:
		"""Customize Setting Source Priority

		Customizes the order of configuration sources for the application.

		Order:
			1. Env file can override everything for local development
			2. Infiscal injects secrets over any config values
			3. Static config.yml values
		
		Returns:
			A tuple of setting sources in the desired order of priority.
		"""
		return (
			init_settings,
			env_settings,
			YamlConfigSettingsSource(settings_cls),
		)
