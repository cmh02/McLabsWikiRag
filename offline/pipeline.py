"""MCLabs Backend - Offline - Pipeline

Author: Chris Hinkson @cmh02

Fetches, chunks, embeds, and stores wiki content for offline retrieval.
"""

import sqlite3
from contextlib import closing
from itertools import tee
from pathlib import Path

from tqdm import tqdm
from google import genai
from pydantic import BaseModel, ConfigDict, Field

from .embeddings import EmbeddingConfig, EmbeddingManager
from .mediawiki import MediaWikiBridge, MediaWikiBridgeConfig


class OfflinePipelineConfig(BaseModel):
	"""Offline Pipeline Configuration

	Defines the wiki source, embedding requests, and SQLite destination.
	"""

	model_config = ConfigDict(frozen=True, strict=True, extra="forbid")

	mediaWiki: MediaWikiBridgeConfig = Field(description="Wiki API, pagination, and chunking settings.")
	embedding: EmbeddingConfig = Field(
		default_factory=lambda: EmbeddingConfig(
			modelName="gemini-embedding-001",
			taskType="RETRIEVAL_DOCUMENT",
			outputDimensions=768,
			requestBatchSize=25,
			requestDelay=1.0,
		),
		description="Model, dimensions, task type, batch size, and pacing for wiki embeddings.",
	)
	databasePath: Path = Field(default=Path("wiki.db"), description="Destination SQLite database file.")


class OfflinePipeline:
	"""Offline pipeline entry point for wiki content."""

	@staticmethod
	def run(config: OfflinePipelineConfig, client: genai.Client) -> None:
		"""Build Wiki Embedding Database

		Streams wiki text through embedding requests and replaces the contents
		of the wiki_chunks table atomically. IDs follow zero-based chunk order.
		Vectors are stored as contiguous, little-endian float32 bytes.

		Args:
		    config (OfflinePipelineConfig): Validated source, embedding, and SQLite settings.
		    client (genai.Client): Configured Gemini client, owned by the caller.

		Raises:
		    sqlite3.Error: The database cannot be opened or written.
		    requests.RequestException: Wiki fetching fails.
		    google.genai.errors.APIError: Gemini rejects an embedding request.
		    ValueError: A chunk or embedding is invalid.
		"""
		with closing(sqlite3.connect(config.databasePath)) as database, database:

			# Replace the dataset in one transaction so a failed build preserves existing rows.
			database.execute("BEGIN")
			database.execute(
				"""
				CREATE TABLE IF NOT EXISTS wiki_chunks (
					id INTEGER PRIMARY KEY,
					text TEXT NOT NULL,
					embedding BLOB NOT NULL
				)
				"""
			)
			database.execute("DELETE FROM wiki_chunks")

			# Track source batches and persisted chunks separately; neither has a known total.
			with (
				tqdm(MediaWikiBridge.getWikiChunks(config.mediaWiki), desc="Fetching wiki", unit="batch") as wikiBatches,
				tqdm(desc="Embedding and writing", unit="chunk") as writtenChunks,
			):
				chunks = (chunk for batch in wikiBatches for _, pageChunks in batch for chunk in pageChunks)
				# Keep the original text aligned with the vectors while buffering only a request batch.
				embeddingInput, rowText = tee(chunks)
				vectors = EmbeddingManager.iterEmbeddings(client, embeddingInput, config.embedding)
				for chunkId, (vector, text) in enumerate(zip(vectors, rowText, strict=True)):
					database.execute(
						"INSERT INTO wiki_chunks (id, text, embedding) VALUES (?, ?, ?)",
						(chunkId, text, vector.astype("<f4", copy=False).tobytes()),
					)
					writtenChunks.update()
