"""
MC-Labs Backend - Routes - Minecraft Server Status Router
Author: @cmh02

Provides a router for all routes concerning minecraft server status.
"""

from fastapi import APIRouter, Request

class MinecraftStatusRouter:
	"""Minecraft Service Router
	
	All endpoints for minecraft server status and information.
	"""

	def __init__(self) -> None:
		
		self.router = APIRouter(prefix="/mcstatus", tags=["mcstatus"])
		self._registerRoutes()

	def _registerRoutes(self) -> None:
		
		self.router.add_api_route(
			"/server-status",
			self.getServerStatus,
			methods=["GET"],
		)
		self.router.add_api_route(
			"/server-player-count",
			self.getServerPlayerCount,
			methods=["GET"],
		)

	def getServerStatus(self, request: Request):
		pass

	def getServerPlayerCount(self, request: Request):
		pass