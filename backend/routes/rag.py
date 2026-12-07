"""
MC-Labs Backend - Routes - RAG Router
Author: @cmh02

Provides a router for all routes concerning the Retrieval-Augmented Generation (RAG) system.
"""

from fastapi import APIRouter, Request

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

	def query(self, request: Request):
		pass