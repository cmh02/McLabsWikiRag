"""MCLabs Backend - Offline - Pipeline

Author: Chris Hinkson @cmh02

Connects source fetching and chunking to offline embedding.
"""

from collections.abc import Iterator

import numpy as np
from google import genai
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict, Field

from .embeddings import EmbeddingManager
from .mediawiki import MediaWikiBridge, MediaWikiBridgeConfig


class OfflinePipelineConfig(BaseModel):
	"""Offline Pipeline Configuration

	Defines the data source for the offline wiki embedding stage.
	"""

	model_config = ConfigDict(frozen=True, strict=True, extra="forbid")

	mediaWiki: MediaWikiBridgeConfig = Field(description="Wiki API, pagination, and chunking settings.")


class OfflinePipeline:
	"""Offline pipeline entry point for wiki content."""

	@staticmethod
	def run(config: OfflinePipelineConfig, client: genai.Client) -> Iterator[tuple[str, str, NDArray[np.float32]]]:
		"""Run Wiki Embedding Pipeline

		Fetches, chunks, and embeds wiki pages incrementally. This stage does
		not write an index; callers decide how to store the results.

		Args:
		    config (OfflinePipelineConfig): Validated wiki source settings.
		    client (genai.Client): Configured Gemini client, kept open during iteration.

		Yields:
		    tuple[str, str, NDArray[np.float32]]: Page title, chunk text, and normalized vector.
		"""

		