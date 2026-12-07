"""
MC-Labs Backend - RAG - Embeddings Manager
Author: @cmh02

Requests and normalizes embeddings for the online RAG pipeline.
"""

# Logging support
import logging
logger = logging.getLogger(__name__)

# Embedding dependencies
import numpy as np
from numpy.typing import NDArray
from google.genai import Client, types

# Internal modules
from backend.config import EmbeddingsConfiguration


class EmbeddingsManager:
	"""Gemini utilities for embedding text in the online pipeline."""

	@staticmethod
	def getVector(client: Client, text: str, config: EmbeddingsConfiguration) -> NDArray[np.float32]:
		"""Embed Text

		Requests an embedding from Gemini and L2-normalizes the result.

		Args:
		    client (Client): Configured Gemini client owned by the caller.
		    text (str): Text to embed. Leading and trailing whitespace is stripped.
		    config (EmbeddingsConfiguration): Model, task type, and output dimensions.

		Returns:
		    NDArray[np.float32]: A unit-length embedding vector.

		Raises:
		    TypeError: Text is not a string.
		    ValueError: Text is blank or Gemini returns a missing or invalid embedding.
		    google.genai.errors.APIError: Gemini rejects the embedding request.
		"""
		if not isinstance(text, str):
			raise TypeError(f"The provided text must be a string !")
		text = text.strip()
		if not text:
			raise ValueError(f"The provided text cannot be empty !")
		try:
			response = client.models.embed_content(
				model=config.model_name,
				contents=text,
				config=types.EmbedContentConfig(
					task_type=config.task_type,
					output_dimensionality=config.output_dimensions,
				),
			)
		except Exception as e:
			logger.exception(f"Encountered an error while requesting embedding from Gemini for text: `{text}` | Exception: {e}!")
			raise e

		if not response.embeddings:
			raise ValueError(f"Failed to get embedding from Gemini for text: `{text}` !")

		return EmbeddingsManager._normalizeVector(
			values=response.embeddings[0].values,
			outputDimensions=config.output_dimensions,
		)

	@staticmethod
	def _normalizeVector(
		values: list[float] | None,
		outputDimensions: int
	) -> NDArray[np.float32]:
		"""Normalize Embedding

		Args:
		    values (list[float] | None): Coordinates returned by Gemini.
		    outputDimensions (int): Expected number of coordinates.

		Returns:
		    NDArray[np.float32]: A unit-length vector suitable for cosine retrieval.

		Raises:
		    ValueError: Coordinates are missing, have the wrong dimension, are not finite, or have zero norm.
		"""
		if values is None:
			raise ValueError(f"Request was made to normalize falsy vector !")
		if len(values) != outputDimensions:
			raise ValueError(f"Request was made to normalize vector with {len(values)} coordinates, but expected {outputDimensions} coordinates !")

		vector = np.asarray(values, dtype=np.float64)
		if not np.isfinite(vector).all():
			raise ValueError(f"Request was made to normalize vector with non-finite coordinates !")

		norm = np.linalg.norm(vector)
		if norm == 0:
			raise ValueError(f"Request was made to normalize vector, but got a zero norm !")
		if not np.isfinite(norm):
			raise ValueError(f"Request was made to normalize vector, but got a non-finite norm !")

		return (vector / norm).astype(np.float32)
