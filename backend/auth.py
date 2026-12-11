"""
MC-Labs Backend - Authentication
Author: @cmh02

Authenticate backend requests before passing them to the application.
"""


import os
from hashlib import sha256
from secrets import compare_digest

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send
from starlette.websockets import WebSocketClose


def loadApiTokenDigest() -> bytes:
	"""Load the API token exclusively from the process environment."""
	token = os.environ.get("API_TOKEN", "")
	if not token or token != token.strip() or "," in token or any(
		not 32 <= ord(character) <= 126 for character in token
	):
		raise RuntimeError("API_TOKEN must be set to a nonblank, header-safe ASCII string")
	return sha256(token.encode("ascii")).digest()


class ApiKeyMiddleware:
	"""Require a single raw Authorization token on HTTP requests."""

	def __init__(self, app: ASGIApp, token_digest: bytes) -> None:
		self.app = app
		self.token_digest = token_digest

	async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:

		# No websockets supported
		if scope["type"] == "websocket":
			await WebSocketClose(code=1008)(scope, receive, send)
			return

		# Ban any other types of connections
		if scope["type"] != "http":
			await self.app(scope, receive, send)
			return

		# Check provided credential
		credentials = [value for name, value in scope["headers"] if name.lower() == b"authorization"]
		if len(credentials) != 1 or not compare_digest(sha256(credentials[0]).digest(), self.token_digest):
			response = JSONResponse(
				{"detail": "Unauthorized"},
				status_code=401,
				headers={"WWW-Authenticate": "ApiKey", "Cache-Control": "no-store"},
			)
			await response(scope, receive, send)
			return

		# Keep the credential out of downstream handlers and application logging
		scope = {
			**scope,
			"headers": [(name, value) for name, value in scope["headers"] if name.lower() != b"authorization"],
		}
		await self.app(scope, receive, send)
