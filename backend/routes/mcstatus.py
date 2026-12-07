"""
MC-Labs Backend - Routes - Minecraft Server Status Router
Author: @cmh02

Provides a router for all routes concerning minecraft server status.
"""

from fastapi import APIRouter, Request

class McStatusRouter:
	"""All endpoints for minecraft server status."""

	def __init__(self) -> None:
		self.router = APIRouter(prefix="/mcstatus", tags=["mcstatus"])
		self._registerRoutes()

	def _registerRoutes(self) -> None:
		pass