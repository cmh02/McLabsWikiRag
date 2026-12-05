'''
MCLabs Backend - Offline - MediaWiki Bridge
Author: Chris Hinkson @cmh02

This module provides all of the necessary utilities for fetching and chunking
MediaWiki content from the MC-Labs Player Wiki. This is designed to a standalone
module, not actually involving the embedding or further pipeline of this data.

MediaWiki content is automatically fetched via API.
'''

'''
MODULE IMPORTS
'''

from collections.abc import Iterator

import requests
from bs4 import BeautifulSoup

'''
MEDIAWIKI BRIDGE CLASS
'''

class MediaWikiBridge:
	"""
	MediaWikiBridge

	Provides utilities for fetching and chunking MediaWiki content from the MC-Labs Player Wiki.
	"""

	def __init__(self, api_url: str = "https://labs-mc.com/w/api.php"):
		"""Configure the MediaWiki Action API endpoint."""
		self.api_url = api_url

	def iter_chunk_batches(self, batch_size: int = 10) -> Iterator[list[tuple[str, list[str]]]]:
		"""Yield batches of (page title, text chunks) in wiki listing order."""
		continuation: dict[str, str] = {}
		while True:
			response = self._request({
				"action": "query",
				"list": "allpages",
				"aplimit": batch_size,
				**continuation,
			})
			batch = []
			for page in response["query"]["allpages"]:
				title = page["title"]
				batch.append((title, self.chunk_page(self._fetch_page_text(title))))
			if batch:
				yield batch

			continuation = response.get("continue", {})
			if not continuation:
				break

	def _fetch_page_text(self, title: str) -> str:
		response = self._request({"action": "parse", "page": title, "prop": "text"})
		return BeautifulSoup(response["parse"]["text"]["*"], "html.parser").get_text()

	def _request(self, params: dict[str, str | int]):
		response = requests.get(self.api_url, params={**params, "format": "json"}, timeout=30)
		response.raise_for_status()
		return response.json()

	@staticmethod
	def chunk_page(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
		"""Split page text into overlapping, whitespace-delimited word windows."""
		if not 0 <= overlap < chunk_size:
			raise ValueError("overlap must be non-negative and less than chunk_size")

		words = text.split()
		return [
			" ".join(words[start:start + chunk_size])
			for start in range(0, len(words), chunk_size - overlap)
		]
