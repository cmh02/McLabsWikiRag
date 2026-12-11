"""
MC-Labs Backend - Routes - RAG Router
Author: @cmh02

Provides a router for all routes concerning the Retrieval-Augmented Generation (RAG) system.
"""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import BaseModel, StringConstraints

from ..config import ApplicationConfig
from ..rag.rag import PipelineResult, RagPipeline


class RagQueryRequest(BaseModel):
	"""RAG Query Request

	Attributes:
	    query (str): Required question. Must be nonblank after trimming whitespace.
	"""

	query: Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1)]


class RAGRouter:
	"""RAG Router
	
	All endpoints for Retrieval-Augmented Generation (RAG).
	"""

	def __init__(self) -> None:
		
		self.router = APIRouter(prefix="/rag", tags=["rag"])
		self._registerRoutes()

	def _registerRoutes(self) -> None:

		self.router.add_api_route(
			"/provider-status",
			self.providerStatus,
			methods=["GET"],
		)
		self.router.add_api_route(
			"/query",
			self.query,
			methods=["POST"],
		)

	def providerStatus(self, request: Request):
		pass

	def query(self, payload: RagQueryRequest) -> PipelineResult | None:
		"""Query the Wiki

		Args:
		    payload (RagQueryRequest): Validated JSON body containing the question.

		Returns:
		    PipelineResult | None: The pipeline result, or JSON null when retrieval finds no match.
		"""
		config = ApplicationConfig.load().rag
		pipeline = RagPipeline()

		# FastAPI runs this handler in a worker thread because the pipeline performs blocking I/O.
		# The pipeline's static method currently requires an explicit instance argument.
		return asyncio.run(pipeline.run(pipeline, payload.query, config))
