"""MCLabs Backend - Offline - MediaWiki Bridge

Author: Chris Hinkson @cmh02

Fetches and chunks content from the MC-Labs Player Wiki independently of the
embedding pipeline.
"""

import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel, TypeAdapter
from collections.abc import Iterator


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


class MediaWikiBridge:
	"""Media Wiki Bridge
	
	Contains static utilities for fetching and chunking MediaWiki content.
	"""

	@staticmethod
	def fetchAndChunkWiki(
		batchSize: int = 10,
		*,
		apiUrl: str,
	) -> Iterator[list[tuple[str, list[str]]]]:
		"""Fetch and Chunk MediaWiki Pages (Iterator)

		Fetches pages in wiki listing order without loading the whole wiki at once.
		Forwards all continuation tokens, including MediaWiki's generic token.
		Batching strategy prevents fetching all pages at once.

		Args:
		    batchSize (int): Maximum number of page titles requested per API call. Defaults to 10.
		    apiUrl (str): MediaWiki Action API endpoint.

		Yields:
		    list[tuple[str, list[str]]]: A batch of titles and their text chunks.

		Raises:
		    requests.RequestException: A wiki request fails.
		    KeyError: The wiki response omits required page data.
		    pydantic.ValidationError: The wiki response contains incorrectly typed page data.
		    ValueError: The API URL is empty or whitespace.
		"""
		if not apiUrl.strip():
			raise ValueError("A MediaWiki API URL is required")

		continuation: dict[str, str] = {}
		while True:
			response = MediaWikiBridge._request(apiUrl, {
				"action": "query",
				"list": "allpages",
				"aplimit": batchSize,
				**continuation,
			})

			# Validate the page listing and prepare a batch of text chunks
			query = _JSON_OBJECT.validate_python(response["query"], strict=True)
			pages = _PAGE_LIST.validate_python(query["allpages"], strict=True)
			batch: list[tuple[str, list[str]]] = []
			for page in pages:
				pageText = MediaWikiBridge._fetchPageText(apiUrl, page.title)
				batch.append((page.title, MediaWikiBridge._chunkPage(pageText)))
			if batch:
				yield batch

			# Advance pagination
			continuation = _CONTINUATION_TOKENS.validate_python(response.get("continue", {}), strict=True)
			if not continuation:
				break

	@staticmethod
	def _chunkPage(text: str, chunkSize: int = 500, overlap: int = 50) -> list[str]:
		"""Chunk MediaWiki Page

		Splits page text into overlapping chunks of whitespace-delimited words.

		Args:
		    text (str): Raw text of the page.
		    chunkSize (int): Maximum number of words per chunk. Defaults to 500.
		    overlap (int): Number of words shared by adjacent chunks when available. Defaults to 50.

		Returns:
		    list[str]: Text chunks in page order.

		Raises:
		    ValueError: The chunk size is not positive, or the overlap is outside the allowed range.
		"""
		# Validate the chunking parameters.
		if chunkSize <= 0:
			raise ValueError(f"The chunk size must be positive; received {chunkSize}.")
		if overlap < 0:
			raise ValueError(f"The chunk overlap must be non-negative; received {overlap}.")
		if overlap >= chunkSize:
			raise ValueError(
				f"The chunk overlap must be smaller than the chunk size; "
				f"received an overlap of {overlap} and a chunk size of {chunkSize}."
			)

		words = text.split()
		return [
			" ".join(words[start:start + chunkSize])
			for start in range(0, len(words), chunkSize - overlap)
		]

	@staticmethod
	def _fetchPageText(apiUrl: str, title: str) -> str:
		"""Fetch MediaWiki Page Text

		Requests the rendered page and extracts its plain text.
		In the default MediaWiki response format, `parse.text["*"]` contains the rendered HTML.

		Args:
		    apiUrl (str): MediaWiki Action API endpoint.
		    title (str): Title of the page to fetch.

		Returns:
		    str: Plain text extracted from the rendered page.

		Raises:
		    requests.RequestException: The page request fails.
		    KeyError: The wiki response omits the rendered page.
		    pydantic.ValidationError: The response contains incorrectly typed rendered page data.
		"""
		response = MediaWikiBridge._request(apiUrl, {"action": "parse", "page": title, "prop": "text"})
		parsedPage = _JSON_OBJECT.validate_python(response["parse"], strict=True)
		textPayload = _JSON_OBJECT.validate_python(parsedPage["text"], strict=True)
		html = _RENDERED_HTML.validate_python(textPayload["*"], strict=True)
		return BeautifulSoup(html, "html.parser").get_text()

	@staticmethod
	def _request(apiUrl: str, params: dict[str, str | int]) -> dict[str, object]:
		"""Request MediaWiki JSON

		Sends an Action API request and decodes the response body.

		Args:
		    apiUrl (str): MediaWiki Action API endpoint.
		    params (dict[str, str | int]): Query parameters for the API action.

		Returns:
		    dict[str, object]: Decoded JSON response. The action determines its fields.

		Raises:
		    requests.RequestException: The request fails or the response is not valid JSON.
		    pydantic.ValidationError: The decoded response is not a JSON object.
		"""
		response = requests.get(apiUrl, params={**params, "format": "json"}, timeout=30)
		response.raise_for_status()
		return _JSON_OBJECT.validate_python(response.json(), strict=True)
