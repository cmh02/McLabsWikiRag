"""
MC-Labs Backend - Routes - Semantic Cache Router

Provides endpoints for reviewing and updating semantic-cache entries.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..config import ApplicationConfig
from ..rag.cache import SemanticCache


class AnswerVerificationUpdate(BaseModel):
	verified: bool


class AnswerTextUpdate(BaseModel):
	text: str = Field(min_length=1)


class CacheRouter:
	"""Semantic Cache Router

	Provides endpoints for listing unverified questions and updating cached answers.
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
			"/answer/latest",
			self.getLatestAnswer,
			methods=["GET"],
		)
		self.router.add_api_route(
			"/answer/{answerId}",
			self.getAnswer,
			methods=["GET"],
		)
		self.router.add_api_route(
			"/answer/{answerId}/verification",
			self.updateAnswerVerification,
			methods=["PATCH"]
		)
		self.router.add_api_route(
			"/answer/{answerId}/text",
			self.updateAnswerText,
			methods=["PATCH"]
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

	def getAnswer(self, answerId: int) -> dict[str, int | str | bool]:
		"""Get an answer and its verification state."""
		config = ApplicationConfig.load().rag
		answer = SemanticCache.getAnswer(config.semantic_cache_database_path, answerId)
		if answer is None:
			raise HTTPException(status_code=404, detail="Answer not found")
		return answer

	def getLatestAnswer(self) -> dict[str, int | str | bool]:
		"""Get the latest answer and its verification state."""
		config = ApplicationConfig.load().rag
		answerId = SemanticCache.getLatestAnswerId(config.semantic_cache_database_path)
		if answerId is None:
			raise HTTPException(status_code=404, detail="Answer not found")
		answer = SemanticCache.getAnswer(config.semantic_cache_database_path, answerId)
		if answer is None:
			raise HTTPException(status_code=404, detail="Answer not found")
		return answer

	def updateAnswerVerification(self, answerId: int, update: AnswerVerificationUpdate) -> dict[str, int | bool]:
		"""Set an answer's verification state."""
		config = ApplicationConfig.load().rag
		if not SemanticCache.updateAnswerVerification(config.semantic_cache_database_path, answerId, update.verified):
			raise HTTPException(status_code=404, detail="Answer not found")
		return {"answerId": answerId, "verified": update.verified}

	def updateAnswerText(self, answerId: int, update: AnswerTextUpdate) -> dict[str, int | str]:
		"""Replace an answer's text."""
		text = update.text.strip()
		if not text:
			raise HTTPException(status_code=422, detail="Answer text cannot be empty")
		config = ApplicationConfig.load().rag
		if not SemanticCache.updateAnswerText(config.semantic_cache_database_path, answerId, text):
			raise HTTPException(status_code=404, detail="Answer not found")
		return {"answerId": answerId, "text": text}
