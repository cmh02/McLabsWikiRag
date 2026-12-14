"""
MC-Labs Backend - Routes - Semantic Cache Router

Provides endpoints for reviewing and verifying semantic-cache entries.
"""

from fastapi import APIRouter, HTTPException

from ..config import ApplicationConfig
from ..rag.cache import SemanticCache


class CacheRouter:
	"""Semantic Cache Router

	Provides endpoints for listing unverified questions and verifying their answers.
	"""

	def __init__(self) -> None:
		"""Initialize Cache Router."""
		self.router = APIRouter(prefix="/cache", tags=["cache"])
		self._registerRoutes()

	def _registerRoutes(self) -> None:
		"""Register cache endpoints."""
		self.router.add_api_route(
			"/unverified",
			self.getUnverifiedQuestions,
			methods=["GET"],
		)
		self.router.add_api_route(
			"/question/{questionId}",
			self.getQuestion,
			methods=["GET"],
		)
		self.router.add_api_route(
			"/question/{questionId}/verify",
			self.verifyQuestion,
			methods=["POST"],
		)

	def getUnverifiedQuestions(self) -> dict[str, list[int]]:
		"""List IDs of questions linked to unverified answers."""
		config = ApplicationConfig.load().rag
		return {"questionIds": SemanticCache.getUnverifiedQuestionIds(config.semantic_cache_database_path)}

	def getQuestion(self, questionId: int) -> dict[str, int | str | bool]:
		"""Get a question, its mapped answer, and verification state."""
		config = ApplicationConfig.load().rag
		question = SemanticCache.getQuestion(config.semantic_cache_database_path, questionId)
		if question is None:
			raise HTTPException(status_code=404, detail="Question not found")
		return question

	def verifyQuestion(self, questionId: int) -> dict[str, int | bool]:
		"""Mark the answer associated with a question as verified."""
		config = ApplicationConfig.load().rag
		if not SemanticCache.verifyQuestion(config.semantic_cache_database_path, questionId):
			raise HTTPException(status_code=404, detail="Question not found")
		return {"questionId": questionId, "verified": True}
