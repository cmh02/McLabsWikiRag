"""MCLabs Backend - Offline - Embedding Manager

Author: Chris Hinkson @cmh02

Converts document chunks into vectors without depending on their source or
how the vectors are stored.
"""

from typing import Annotated

import numpy as np
from google import genai
from google.genai import types
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class EmbeddingConfig(BaseModel):
	"""Embedding Configuration

	Defines the model, task, vector size, and request batching for input text.
	"""
	model_config = ConfigDict(frozen=True, strict=True, extra="forbid")

	modelName: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] = Field(
		description="Gemini embedding model identifier, such as gemini-embedding-001."
	)
	outputDimensions: int = Field(gt=0, description="Number of coordinates requested per embedding.")
	taskType: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] = Field(
		description="Gemini task type, such as RETRIEVAL_DOCUMENT for indexed documents."
	)
	requestBatchSize: int = Field(gt=0, description="Maximum number of chunks sent in one API request.")


class EmbeddingManager:
	"""Gemini utilities for embedding text."""

	@staticmethod
	def embed(
		client: genai.Client,
		chunks: list[str],
		config: EmbeddingConfig,
	) -> list[NDArray[np.float32]]:
		"""Embed Text Chunks

		Requests the configured number of dimensions directly from Gemini and
		L2-normalizes each result.

		Args:
		    client (genai.Client): Configured Gemini client owned by the caller.
		    chunks (list[str]): Text chunks in input order.
		    config (EmbeddingConfig): Validated model, task, dimension, and batch settings.

		Returns:
		    list[NDArray[np.float32]]: One unit-length vector per chunk, in input order.

		Raises:
		    google.genai.errors.APIError: Gemini rejects an embedding request.
		    ValueError: A chunk is blank or Gemini returns missing or invalid vectors.
		"""
		# Validate the chunks before issuing requests.
		for chunkIndex, chunk in enumerate(chunks):
			if not chunk.strip():
				raise ValueError(f"The chunk at index {chunkIndex} must not be blank.")

		# Request and normalize each batch without reordering the results.
		vectors: list[NDArray[np.float32]] = []
		for offset in range(0, len(chunks), config.requestBatchSize):
			batch = chunks[offset:offset + config.requestBatchSize]
			response = client.models.embed_content(
				model=config.modelName,
				contents=batch,
				config=types.EmbedContentConfig(
					task_type=config.taskType,
					output_dimensionality=config.outputDimensions,
				),
			)
			embeddings = response.embeddings or []
			if len(embeddings) != len(batch):
				raise ValueError(
					f"Gemini returned {len(embeddings)} embeddings for {len(batch)} chunks "
					f"starting at index {offset}."
				)

			for chunkIndex, embedding in enumerate(embeddings, start=offset):
				vectors.append(
					EmbeddingManager._normalizeVector(embedding.values, chunkIndex, config.outputDimensions)
				)

		return vectors

	@staticmethod
	def _normalizeVector(
		values: list[float] | None,
		chunkIndex: int,
		outputDimensions: int,
	) -> NDArray[np.float32]:
		"""Normalize Embedding

		Args:
		    values (list[float] | None): Coordinates returned by Gemini.
		    chunkIndex (int): Position of the source chunk in the input.
		    outputDimensions (int): Expected number of coordinates.

		Returns:
		    NDArray[np.float32]: A unit-length vector suitable for cosine retrieval.

		Raises:
		    ValueError: Coordinates are missing, have the wrong dimension, are not finite, or have zero norm.
		"""
		if values is None:
			raise ValueError(f"Gemini returned no coordinates for chunk {chunkIndex}.")
		if len(values) != outputDimensions:
			raise ValueError(
				f"Gemini returned {len(values)} coordinates for chunk {chunkIndex}; "
				f"expected {outputDimensions}."
			)

		vector = np.asarray(values, dtype=np.float64)
		if not np.isfinite(vector).all():
			raise ValueError(f"Gemini returned non-finite coordinates for chunk {chunkIndex}.")

		norm = np.linalg.norm(vector)
		if norm == 0:
			raise ValueError(f"Gemini returned a zero-length vector for chunk {chunkIndex}.")
		if not np.isfinite(norm):
			raise ValueError(f"Gemini returned a vector with a non-finite norm for chunk {chunkIndex}.")

		return (vector / norm).astype(np.float32)
