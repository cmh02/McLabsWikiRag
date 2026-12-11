"""
MC-Labs Backend - RAG - Semantic Cache
Author: @cmh02

Searches and updates the SQLite cache produced by the offline pipeline.
"""

# Provide logging throughout module
import logging
logger = logging.getLogger(__name__)

# General dependencies
from enum import IntEnum
from pathlib import Path
from contextlib import closing

# Vector support
import numpy as np
from numpy.typing import NDArray

# Database support
import sqlite3
from typing import cast

from ._vector_search import openVectorDatabase


class SemanticCacheVerificationStatus(IntEnum):
	"""Verification states stored on cached answers."""

	UNVERIFIED = 0
	VERIFIED = 1


class SemanticCache:
	"""SQLite-backed semantic lookup for previously answered questions."""

	@staticmethod
	def checkSemanticCache(
		vector: NDArray[np.float32],
		path: Path,
		status: SemanticCacheVerificationStatus = SemanticCacheVerificationStatus.VERIFIED,
	) -> tuple[float, str, str]:
		"""Check Semantic Cache

		Searches cached questions by cosine similarity. The caller must use the
		same embedding model, task type, and dimensions used to build the cache.

		Args:
		    vector (NDArray[np.float32]): Normalized query embedding.
		    path (Path): SQLite cache database path.
		    status (SemanticCacheVerificationStatus): Answer status to search.

		Returns:
		    tuple[float, str, str]: Confidence in [0, 1], matched question, and
		        matched answer, or (0.0, "", "") when no eligible entry exists.

		Raises:
		    apsw.Error: The existing cache cannot be opened or searched.
		"""
		if not path.exists():
			return 0.0, "", ""

		with openVectorDatabase(path) as database:
			match = database.execute(
				"""
				SELECT vec_distance_cosine(q.embedding, ?) AS distance, q.text, a.text
				FROM questions AS q
				JOIN answers AS a ON a.id = q.answer_id
				WHERE a.verified = ?
				ORDER BY distance ASC NULLS LAST, q.id DESC
				LIMIT 1
				""",
				(vector.astype("<f4", copy=False).tobytes(), status),
			).fetchone()

		if match is None or match[0] is None:
			return 0.0, "", ""

		distance, question, answer = match
		return max(0.0, min(1.0, 1.0 - distance)), question, answer

	@staticmethod
	def updateSemanticCache(
		question: str,
		answer: str,
		vector: NDArray[np.float32],
		path: Path,
		status: SemanticCacheVerificationStatus = SemanticCacheVerificationStatus.UNVERIFIED,
	) -> tuple[int, int]:
		"""Update Semantic Cache

		Stores a question and answer atomically, creating the database schema
		if needed. Repeating the same question, answer, and status refreshes
		the existing vector instead of inserting another row.

		Args:
		    question (str): Question text to store.
		    answer (str): Answer text to store.
		    vector (NDArray[np.float32]): Normalized embedding of the question.
		    path (Path): SQLite cache database path.
		    status (SemanticCacheVerificationStatus): Verification status of the answer.

		Returns:
		    tuple[int, int]: Question ID and answer ID for the stored cache entry.

		Raises:
		    ValueError: The question or answer is blank.
		    sqlite3.Error: The cache cannot be opened or written.
		"""
		question = question.strip()
		if not question:
			raise ValueError("The provided question cannot be empty !")
		if not answer.strip():
			raise ValueError("The provided answer cannot be empty !")

		embedding = vector.astype("<f4", copy=False).tobytes()
		with closing(sqlite3.connect(path)) as database, database:
			database.execute("PRAGMA foreign_keys = ON")
			database.execute("BEGIN IMMEDIATE")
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
			updated = database.execute(
				"""
				UPDATE questions SET embedding = ?
				WHERE text = ? AND answer_id IN (
					SELECT id FROM answers WHERE text = ? AND verified = ?
				)
				""",
				(embedding, question, answer, status),
			)
			if updated.rowcount == 0:
				inserted = database.execute(
					"INSERT INTO answers (text, verified) VALUES (?, ?)", (answer, status)
				)
				answerId = cast(int, inserted.lastrowid)
				questionInsert = database.execute(
					"INSERT INTO questions (text, embedding, answer_id) VALUES (?, ?, ?)",
					(question, embedding, answerId),
				)
				questionId = cast(int, questionInsert.lastrowid)
			else:
				match = database.execute(
					"""
					SELECT q.id, a.id
					FROM questions AS q
					JOIN answers AS a ON a.id = q.answer_id
					WHERE q.text = ? AND a.text = ? AND a.verified = ?
					ORDER BY q.id DESC
					LIMIT 1
					""",
					(question, answer, status),
				).fetchone()
				if match is None:
					raise sqlite3.IntegrityError("Updated semantic cache entry could not be retrieved")
				questionId, answerId = match

		return questionId, answerId
