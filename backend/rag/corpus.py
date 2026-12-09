"""
MC-Labs Backend - RAG - Wiki Corpus
Author: @cmh02

Searches the SQLite wiki corpus produced by the offline pipeline.
"""

from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from backend.rag._vector_search import openVectorDatabase


class WikiCorpus:
	"""Read-only similarity search over embedded wiki chunks."""

	@staticmethod
	def search(vector: NDArray[np.float32], path: Path, topK: int) -> list[tuple[float, str]]:
		"""Search Wiki Corpus

		Ranks wiki chunks by cosine similarity to a precomputed query embedding.

		Args:
		    vector (NDArray[np.float32]): Normalized retrieval-query embedding.
		    path (Path): Path to the SQLite wiki corpus.
		    topK (int): Maximum number of chunks to return; zero disables retrieval.

		Returns:
		    list[tuple[float, str]]: Confidence in [0, 1] and text for each
		        match, best first. Empty if no corpus or eligible chunks exist.

		Raises:
		    ValueError: The requested number of chunks is negative.
		    apsw.Error: The existing database cannot be opened or searched.
		"""
		if topK < 0:
			raise ValueError("The requested number of wiki chunks cannot be negative !")
		if topK == 0 or not path.exists():
			return []

		with openVectorDatabase(path) as database:
			rows = database.execute(
				"""
				SELECT vec_distance_cosine(embedding, ?) AS distance, text
				FROM wiki_chunks
				ORDER BY distance ASC NULLS LAST, id ASC
				LIMIT ?
				""",
				(vector.astype("<f4", copy=False).tobytes(), topK),
			)
			return [
				(max(0.0, min(1.0, 1.0 - distance)), text)
				for distance, text in rows
				if distance is not None
			]
