"""
MC-Labs Backend - Application Logging
Author: @cmh02

Mirrors application logs to a Discord webhook without blocking requests.
"""

import asyncio
import logging
import math
import sys
from queue import Empty, Full, Queue
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from .config import DiscordWebhookConfig, LoggingConfig

logger = logging.getLogger(__name__)


class _DiscordLogHandler(logging.Handler):
	"""Queue application records for an async webhook worker."""

	def __init__(self, loop: asyncio.AbstractEventLoop, config: DiscordWebhookConfig) -> None:
		super().__init__(config.level)
		self.loop = loop
		self.events = frozenset(config.events)
		self.pending: Queue[logging.LogRecord] = Queue(maxsize=256)
		self.ready = asyncio.Event()
		self.stopping = False
		self.dropped = 0

	def emit(self, record: logging.LogRecord) -> None:
		"""Enqueue Log Record

		Args:
		    record (logging.LogRecord): Application event to forward.
		"""
		if self.stopping or getattr(record, "local_only", False):
			return
		if self.events and getattr(record, "event", None) not in self.events:
			return
		try:
			self.pending.put_nowait(record)
		except Full:
			self.dropped += 1
		else:
			self.loop.call_soon_threadsafe(self.ready.set)

	async def deliver(self, client: httpx.AsyncClient, url: str) -> None:
		"""Deliver Queued Logs

		Args:
		    client (httpx.AsyncClient): Client owned by the logging lifespan.
		    url (str): Discord webhook URL.
		"""
		while True:
			try:
				record = self.pending.get_nowait()
			except Empty:
				if self.stopping:
					return
				await self.ready.wait()
				self.ready.clear()
				continue

			message = self.format(record)
			payload = {
				"content": message.encode("utf-16-le", errors="replace")[:4000].decode("utf-16-le", errors="ignore"),
				"allowed_mentions": {"parse": []},
			}
			try:
				for _ in range(2):
					response = await client.post(url, json=payload)
					if response.status_code != 429:
						break
					try:
						delay = float(response.headers.get("Retry-After", "1"))
					except ValueError:
						delay = 1.0
					await asyncio.sleep(delay if math.isfinite(delay) and delay >= 0 else 1.0)
				if not response.is_success:
					logger.warning("Discord log delivery returned HTTP %s", response.status_code,
						extra={"local_only": True})
			except (httpx.RequestError, httpx.InvalidURL) as error:
				# HTTP exceptions can contain the secret webhook URL.
				logger.warning("Discord log delivery failed: %s", type(error).__name__,
					extra={"local_only": True})


@asynccontextmanager
async def backendLogging(config: LoggingConfig) -> AsyncGenerator[None, None]:
	"""Configure Backend Logging

	Args:
	    config (LoggingConfig): Console and optional Discord destination settings.

	Yields:
	    None: Control while console and optional Discord logging are active.
	"""
	applicationLogger = logging.getLogger(__package__)
	previousLevel, previousPropagation = applicationLogger.level, applicationLogger.propagate
	formatter = logging.Formatter("%(levelname)s %(name)s: %(message)s")
	console = logging.StreamHandler(sys.stdout)
	console.setFormatter(formatter)
	console.setLevel(config.console_level)
	applicationLogger.addHandler(console)
	applicationLogger.setLevel(console.level)
	applicationLogger.propagate = False
	try:
		webhookUrl = config.discord.url
		url = webhookUrl.get_secret_value().strip() if webhookUrl else ""
		if not url:
			yield
			return

		async with httpx.AsyncClient(timeout=3.0) as client:
			handler = _DiscordLogHandler(asyncio.get_running_loop(), config.discord)
			handler.setFormatter(formatter)
			applicationLogger.addHandler(handler)
			applicationLogger.setLevel(min(console.level, handler.level))
			worker = asyncio.create_task(handler.deliver(client, url))
			try:
				yield
			finally:
				applicationLogger.removeHandler(handler)
				handler.stopping = True
				handler.ready.set()
				try:
					await asyncio.wait_for(worker, timeout=5.0)
				except TimeoutError:
					logger.warning("Timed out draining Discord logs at shutdown")
				finally:
					handler.close()
				if handler.dropped:
					logger.warning("Dropped %d Discord logs because the queue was full", handler.dropped)
	finally:
		applicationLogger.removeHandler(console)
		applicationLogger.setLevel(previousLevel)
		applicationLogger.propagate = previousPropagation
		console.close()
