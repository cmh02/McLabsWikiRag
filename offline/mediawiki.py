"""MCLabs Backend - Offline - MediaWiki Bridge

Author: Chris Hinkson @cmh02

Fetches and chunks content from the MC-Labs Player Wiki independently of the
embedding pipeline.
"""

from collections.abc import Iterator
from typing import Self

import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator, model_validator


"""
PYDANTIC ELEMENTS

These are used to validate the structure of MediaWiki JSON responses and their fields.
All requests use strict validation to ensure data flow stays correct.
"""

# Pydantic model for MediaWiki page titles
class _PageTitle(BaseModel):
	title: str

# Individual TypeAdapters for each JSON structure
_JSON_OBJECT: TypeAdapter[dict[str, object]] = TypeAdapter(dict[str, object])
_PAGE_LIST: TypeAdapter[list[_PageTitle]] = TypeAdapter(list[_PageTitle])
_CONTINUATION_TOKENS: TypeAdapter[dict[str, str]] = TypeAdapter(dict[str, str])
_RENDERED_HTML: TypeAdapter[str] = TypeAdapter(str)

class MediaWikiBridgeConfig(BaseModel):
	"""MediaWiki Bridge Configuration

	Controls API requests, pagination, and page chunking for one fetch.

	Attributes:
	    apiUrl (str): Required MediaWiki Action API endpoint, typically ending in /api.php.
	    batchSize (int): Maximum page titles per listing request. Defaults to 10.
	    chunkSize (int): Maximum words per chunk. Defaults to 500.
	    overlap (int): Words shared by adjacent chunks when available. Defaults to 50
	        and must be smaller than chunkSize.
	    requestTimeoutSeconds (float): Connect and read timeout per request. Defaults to 30 seconds.
	"""
	model_config = ConfigDict(frozen=True, strict=True, extra="forbid")

	apiUrl: str = Field(description="MediaWiki Action API endpoint, typically ending in /api.php.")
	batchSize: int = Field(default=10, gt=0, description="Maximum page titles requested per listing call.")
	chunkSize: int = Field(default=500, gt=0, description="Maximum words per chunk.")
	overlap: int = Field(default=50, ge=0, description="Words shared by adjacent chunks, when available.")
	requestTimeoutSeconds: float = Field(
		default=30.0,
		gt=0,
		allow_inf_nan=False,
		description="Connect and read timeout, in seconds, for each API request.",
	)

	@field_validator("apiUrl")
	@classmethod
	def _validateApiUrl(cls, apiUrl: str) -> str:
		"""Validate MediaWiki API URL

		Args:
		    apiUrl (str): Caller-supplied MediaWiki endpoint.

		Returns:
		    str: The endpoint with surrounding whitespace removed.

		Raises:
		    ValueError: The endpoint is empty or whitespace.
		"""
		if not apiUrl.strip():
			raise ValueError("The MediaWiki API URL must not be empty or whitespace.")
		return apiUrl.strip()

	@model_validator(mode="after")
	def _validateChunkOverlap(self) -> Self:
		"""Validate Chunk Overlap

		Returns:
		    Self: The validated configuration.

		Raises:
		    ValueError: The overlap is greater than or equal to the chunk size.
		"""
		if self.overlap >= self.chunkSize:
			raise ValueError(
				f"The chunk overlap must be smaller than the chunk size; "
				f"received an overlap of {self.overlap} and a chunk size of {self.chunkSize}."
			)
		return self

class MediaWikiBridge:
	"""Media Wiki Bridge
	
	Contains static utilities for fetching and chunking MediaWiki content.
	"""

	@staticmethod
	def getWikiChunks(
		config: MediaWikiBridgeConfig,
	) -> Iterator[list[tuple[str, list[str]]]]:
		"""Fetch and Chunk MediaWiki Pages (Iterator)

		Fetches pages in wiki listing order without loading the whole wiki at once.
		Forwards all continuation tokens, including MediaWiki's generic token.
		Batching strategy prevents fetching all pages at once.

		Args:
		    config (MediaWikiBridgeConfig): Validated request and chunking settings.

		Yields:
		    list[tuple[str, list[str]]]: A batch of titles and their text chunks.

		Raises:
		    requests.RequestException: A wiki request fails.
		    KeyError: The wiki response omits required page data.
		    pydantic.ValidationError: The wiki response contains incorrectly typed page data.
		"""
		continuation: dict[str, str] = {}
		while True:
			response = MediaWikiBridge._request(config, {
				"action": "query",
				"list": "allpages",
				"aplimit": config.batchSize,
				**continuation,
			})

			# Validate the page listing and prepare a batch of text chunks
			query = _JSON_OBJECT.validate_python(response["query"], strict=True)
			pages = _PAGE_LIST.validate_python(query["allpages"], strict=True)
			batch: list[tuple[str, list[str]]] = []
			for page in pages:
				pageText = MediaWikiBridge._fetchPageText(config, page.title)
				chunks = MediaWikiBridge._chunkPage(pageText, config.chunkSize, config.overlap)
				batch.append((page.title, chunks))
			if batch:
				yield batch

			# Advance pagination
			continuation = _CONTINUATION_TOKENS.validate_python(response.get("continue", {}), strict=True)
			if not continuation:
				break

	@staticmethod
	def _chunkPage(text: str, chunkSize: int, overlap: int) -> list[str]:
		"""Chunk MediaWiki Page

		Splits page text into overlapping chunks of whitespace-delimited words.

		Args:
		    text (str): Raw text of the page.
		    chunkSize (int): Validated maximum number of words per chunk.
		    overlap (int): Validated number of words shared by adjacent chunks when available.

		Returns:
		    list[str]: Text chunks in page order.
		"""
		words = text.split()
		return [
			" ".join(words[start:start + chunkSize])
			for start in range(0, len(words), chunkSize - overlap)
		]

	@staticmethod
	def _fetchPageText(config: MediaWikiBridgeConfig, title: str) -> str:
		"""Fetch MediaWiki Page Text

		Requests the rendered page and extracts its plain text.
		In the default MediaWiki response format, `parse.text["*"]` contains the rendered HTML.

		Args:
		    config (MediaWikiBridgeConfig): Validated API endpoint and timeout.
		    title (str): Title of the page to fetch.

		Returns:
		    str: Plain text extracted from the rendered page.

		Raises:
		    requests.RequestException: The page request fails.
		    KeyError: The wiki response omits the rendered page.
		    pydantic.ValidationError: The response contains incorrectly typed rendered page data.
		"""
		response = MediaWikiBridge._request(config, {"action": "parse", "page": title, "prop": "text"})
		parsedPage = _JSON_OBJECT.validate_python(response["parse"], strict=True)
		textPayload = _JSON_OBJECT.validate_python(parsedPage["text"], strict=True)
		html = _RENDERED_HTML.validate_python(textPayload["*"], strict=True)
		return BeautifulSoup(html, "html.parser").get_text()

	@staticmethod
	def _request(config: MediaWikiBridgeConfig, params: dict[str, str | int]) -> dict[str, object]:
		"""Request MediaWiki JSON

		Sends an Action API request and decodes the response body.

		Args:
		    config (MediaWikiBridgeConfig): Validated API endpoint and timeout.
		    params (dict[str, str | int]): Query parameters for the API action.

		Returns:
		    dict[str, object]: Decoded JSON response. The action determines its fields.

		Raises:
		    requests.RequestException: The request fails or the response is not valid JSON.
		    pydantic.ValidationError: The decoded response is not a JSON object.
		"""
		response = requests.get(
			url = config.apiUrl,
			params = {
				**params,
				"format": "json"
			},
			timeout = config.requestTimeoutSeconds
		)
		response.raise_for_status()
		return _JSON_OBJECT.validate_python(response.json(), strict=True)
