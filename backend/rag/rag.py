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
from backend.rag.embeddings import EmbeddingsManager

# Pipeline dependencies
import time
import numpy as np
from enum import Enum
from numpy.typing import NDArray
from google.genai import Client
from pydantic import BaseModel, ConfigDict

class SemanticCacheVerificationStatus(Enum):
	"""Semantic Cache Verification Status

	Enumerates the possible verification statuses for semantic cache entries.
	"""
	UNVERIFIED = 0
	VERIFIED = 1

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
			vector: NDArray[np.float32] = EmbeddingsManager.getVector(client, query, config.embeddings)

		# Check semantic cache for pre-defined answers to avoid gen model calls if high confidence
		cacheConfidence, cacheQuestion, cacheAnswer = RagPipeline._checkSemanticCache(vector, config)
		if cacheConfidence >= config.semantic_cache_confidence_threshold:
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

	@staticmethod
	def _checkSemanticCache(vector: NDArray[np.float32], config: RagConfiguration, status: SemanticCacheVerificationStatus = SemanticCacheVerificationStatus.VERIFIED) -> tuple[float, str, str]:
		"""Check Semantic Cache

		Checks the semantic cache for pre-defined answers to avoid generative model calls.

		Args:
			vector (NDArray[np.float32]): The normalized embedding vector for the query.
			config (RagConfiguration): Configuration for the RAG system.
			status (SemanticCacheVerificationStatus): Verification status of the cached answer. Defaults to VERIFIED.

		Returns:
			Tuple like (
				confidence (float): Confidence score of most-similar cached answer
				semantic_question (str): Most-similar cached question
				semantic_answer (str): Answer to most-similar cached question
			)
		"""

		confidence: float = 0.0
		semantic_question: str = ""
		semantic_answer: str = ""

		return (
			confidence,
			semantic_question,
			semantic_answer
		)

	@staticmethod
	async def _cacheSemanticAnswer(vector: NDArray[np.float32], question: str, answer: str, config: RagConfiguration, status: SemanticCacheVerificationStatus = SemanticCacheVerificationStatus.UNVERIFIED) -> None:
		"""Cache Semantic Answer

		Caches the provided answer in the semantic cache for future queries.

		Args:
			vector (NDArray[np.float32]): The normalized embedding vector for the query.
			question (str): The question to cache.
			answer (str): The answer to cache.
			config (RagConfiguration): Configuration for the RAG system.
			status (SemanticCacheVerificationStatus): Verification status of the cached answer. Defaults to UNVERIFIED.
		"""
		pass
