"""
MC-Labs Backend - Rag Pipeline
Author: @cmh02

Provides the core pipeline for RAG.
"""

# Provide logging throughout module
import logging
logger = logging.getLogger(__name__)

# Configuration scoped to RAG pipeline
from backend.config import RagConfiguration
from backend.rag.cache import SemanticCache
from backend.rag.embeddings import EmbeddingsManager

# Pipeline dependencies
import time
from enum import Enum
from google.genai import Client
from pydantic import BaseModel, ConfigDict

class PipelineAnswerSource(Enum):
	"""Pipeline Answer Source

	Enumerates the possible sources of answers in the RAG pipeline.
	"""
	SEMANTIC_CACHE = "semantic_cache"
	GEN_MODEL = "gen_model"
	NONE = "none"

class FrozenResult(BaseModel):
    model_config = ConfigDict(frozen=True)

class PipelineResult(FrozenResult):
	"""Pipeline Result

	Represents the result of a RAG pipeline run.
	"""
	confidence: float
	question: str
	answer: str
	time: float
	source: PipelineAnswerSource

class RagPipeline:
	"""RAG Pipeline

	Provides the core pipeline for Retrieval-Augmented Generation (RAG).
	"""

	@staticmethod
	async def run(self, query: str, config: RagConfiguration):
		"""Run RAG Pipeline

		Runs the RAG pipeline using the provided query and configuration.

		Args:
			query (str): The query to process through the RAG pipeline.
			config (RagConfiguration): Configuration for the RAG system.
		"""

		# Track time for each query with response
		startTime: float = time.perf_counter()

		# Validate and clean query
		if not query:
			raise ValueError("The provided query cannot be empty !")
		if not isinstance(query, str):
			raise TypeError("The provided query must be a string !")
		query = query.strip()
		if not query:
			raise ValueError("The provided query cannot be empty !.")

		if not config.api_key:
			raise ValueError("The provided configuration must include a valid API key !")
		with Client(api_key=config.api_key) as client:
			vector = EmbeddingsManager.getVector(client, query, config.embeddings)

		# Check semantic cache for pre-defined answers to avoid gen model calls if high confidence
		cacheConfidence, cacheQuestion, cacheAnswer = SemanticCache.checkSemanticCache(
			vector, config.semantic_cache_database_path
		)
		if cacheAnswer and cacheConfidence >= config.semantic_cache_confidence_threshold:
			logger.info(f"Found matching question in semantic cache with confidence `{cacheConfidence}` for query `{query}` ! Matched question: `{cacheQuestion}` | Matched answer: `{cacheAnswer}` !")
			return PipelineResult(
				confidence=cacheConfidence,
				question=cacheQuestion,
				answer=cacheAnswer,
				time=time.perf_counter() - startTime,
				source=PipelineAnswerSource.SEMANTIC_CACHE
			)

		# Get top k chunks using the vector

		# Check if highest chunk is above threshold

		# Build prompt for gen model

		# Query gen model
		answer = ""

		# Create background task to update semantic cache with new question and answer

		# Return response
