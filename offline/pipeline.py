"""MCLabs Backend - Offline - Pipeline

Author: Chris Hinkson @cmh02

Builds SQLite datasets for wiki retrieval and the semantic cache.
"""

import sqlite3
from contextlib import closing
from itertools import tee
from pathlib import Path
from typing import Annotated

from google import genai
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter, field_validator
from tqdm import tqdm

from .embeddings import EmbeddingConfig, EmbeddingManager
from .mediawiki import MediaWikiBridge, MediaWikiBridgeConfig


class WikiCorpusPipelineConfig(BaseModel):
	"""Wiki Corpus Pipeline Configuration

	Defines the wiki source, embedding requests, and SQLite destination.

	Attributes:
	    mediaWiki (MediaWikiBridgeConfig): Required wiki endpoint, pagination, and chunking settings.
	    embedding (EmbeddingConfig): Defaults to Gemini Embedding 001 with RETRIEVAL_DOCUMENT,
	        768 dimensions, 25 chunks per request, and a one-second request delay.
	    databasePath (Path): SQLite destination. Defaults to wiki.db in the current directory.
	"""

	model_config = ConfigDict(frozen=True, strict=True, extra="forbid")

	mediaWiki: MediaWikiBridgeConfig = Field(description="Wiki API, pagination, and chunking settings.")
	embedding: EmbeddingConfig = Field(
		default_factory=lambda: EmbeddingConfig(
			modelName="gemini-embedding-001",
			taskType="RETRIEVAL_DOCUMENT",
			outputDimensions=768,
			requestBatchSize=25,
			requestDelay=60.0,
		),
		description="Model, dimensions, task type, batch size, and pacing for wiki embeddings.",
	)
	databasePath: Path = Field(default=Path("wiki.db"), description="Destination SQLite database file.")


class SemanticCachePipelineConfig(BaseModel):
	"""Semantic Cache Pipeline Configuration

	Defines the source file, embedding requests, and SQLite destination.

	Attributes:
	    inputPath (Path): Required JSON file containing question groups and their verified answers.
	    databasePath (Path): SQLite destination. Defaults to semantic_cache.db in the current directory.
	    embedding (EmbeddingConfig): Must use SEMANTIC_SIMILARITY. Defaults to Gemini Embedding 001
	        with 768 dimensions, 25 questions per request, and a one-second request delay.
	"""

	model_config = ConfigDict(frozen=True, strict=True, extra="forbid")

	inputPath: Path = Field(description="JSON file containing question groups and their verified answers.")
	databasePath: Path = Field(default=Path("semantic_cache.db"), description="Destination SQLite database file.")
	embedding: EmbeddingConfig = Field(
		default_factory=lambda: EmbeddingConfig(
			modelName="gemini-embedding-001",
			taskType="SEMANTIC_SIMILARITY",
			outputDimensions=768,
			requestBatchSize=25,
			requestDelay=60.0,
		),
		description="Embedding model, dimensions, and request pacing for semantic similarity.",
	)

	@field_validator("embedding")
	@classmethod
	def _validateEmbeddingTask(cls, embedding: EmbeddingConfig) -> EmbeddingConfig:
		"""Validate Semantic Cache Embedding Task

		Args:
		    embedding (EmbeddingConfig): Settings for embedding cache questions.

		Returns:
		    EmbeddingConfig: The validated settings.

		Raises:
		    ValueError: The task type is not SEMANTIC_SIMILARITY.
		"""
		if embedding.taskType != "SEMANTIC_SIMILARITY":
			raise ValueError(
				f"The semantic cache requires SEMANTIC_SIMILARITY; received {embedding.taskType!r}."
			)
		return embedding


_NonBlankText = Annotated[str, StringConstraints(pattern=r"\S")]


class _SemanticCacheEntry(BaseModel):
	"""Semantic Cache Entry

	Groups alternate phrasings of a question under one verified answer.
	"""

	model_config = ConfigDict(strict=True, extra="forbid")

	questions: list[_NonBlankText] = Field(min_length=1, description="Alternate question phrasings to embed.")
	answer: _NonBlankText = Field(description="Verified answer shared by all questions in this group.")


_CACHE_ENTRIES: TypeAdapter[list[_SemanticCacheEntry]] = TypeAdapter(list[_SemanticCacheEntry])


class OfflinePipeline:
	"""Offline pipeline entry points for the wiki and semantic cache."""

	@staticmethod
	def runWikiCorpus(config: WikiCorpusPipelineConfig, client: genai.Client) -> None:
		"""Build Wiki Embedding Database

		Streams wiki text through embedding requests and replaces the contents
		of the wiki_chunks table atomically. IDs follow zero-based chunk order.
		Vectors are stored as contiguous, little-endian float32 bytes.

		Args:
		    config (WikiCorpusPipelineConfig): Validated source, embedding, and SQLite settings.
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

	@staticmethod
	def runSemanticCache(config: SemanticCachePipelineConfig, client: genai.Client) -> None:
		"""Build Semantic Cache Database

		Validates the JSON source before replacing the cache in one transaction.
		Each input group has one verified answer and one embedding per question.
		IDs are zero-based and follow input order. Embeddings are little-endian
		float32 bytes.

		Args:
		    config (SemanticCachePipelineConfig): Validated input, embedding, and SQLite settings.
		    client (genai.Client): Configured Gemini client, owned by the caller.

		Raises:
		    OSError: The source file cannot be read.
		    pydantic.ValidationError: The source is not valid cache JSON.
		    sqlite3.Error: The destination cannot be opened or written.
		    google.genai.errors.APIError: Gemini rejects an embedding request.
		    ValueError: Gemini returns invalid embeddings.
		"""
		entries = _CACHE_ENTRIES.validate_json(config.inputPath.read_bytes(), strict=True)
		questionCount = sum(len(entry.questions) for entry in entries)

		with closing(sqlite3.connect(config.databasePath)) as database, database:
			# Prepare the related tables and replace the existing cache atomically.
			database.execute("PRAGMA foreign_keys = ON")
			database.execute("BEGIN")
			database.execute(
				"""
				CREATE TABLE IF NOT EXISTS answers (
					id INTEGER PRIMARY KEY,
					text TEXT NOT NULL,
					verified INTEGER NOT NULL CHECK (verified IN (0, 1))
				)
				"""
			)
			database.execute(
				"""
				CREATE TABLE IF NOT EXISTS questions (
					id INTEGER PRIMARY KEY,
					text TEXT NOT NULL,
					embedding BLOB NOT NULL,
					answer_id INTEGER NOT NULL REFERENCES answers (id)
				)
				"""
			)
			database.execute("DELETE FROM questions")
			database.execute("DELETE FROM answers")
			database.executemany(
				"INSERT INTO answers (id, text, verified) VALUES (?, ?, 1)",
				((answerId, entry.answer) for answerId, entry in enumerate(entries)),
			)

			# Keep each question paired with its answer while requesting embeddings in batches.
			questions = (
				(answerId, question)
				for answerId, entry in enumerate(entries)
				for question in entry.questions
			)
			embeddingInput, questionRows = tee(questions)
			vectors = EmbeddingManager.iterEmbeddings(
				client, (question for _, question in embeddingInput), config.embedding
			)
			with tqdm(total=questionCount, desc="Embedding and writing cache", unit="question") as writtenQuestions:
				for questionId, (vector, (answerId, question)) in enumerate(zip(vectors, questionRows, strict=True)):
					database.execute(
						"INSERT INTO questions (id, text, embedding, answer_id) VALUES (?, ?, ?, ?)",
						(questionId, question, vector.astype("<f4", copy=False).tobytes(), answerId),
					)
					writtenQuestions.update()
