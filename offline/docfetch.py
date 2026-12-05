'''
MCLabs Wiki RAG - Document Fetch and Embedding

Author: Chris Hinkson @cmh02
'''

'''
MODULE IMPORTS
'''

# System
import logging
import os
import json
import datetime
from collections.abc import Iterable

# Vector Database
import faiss

# Data Handling
import numpy as np

# Google API
from google import genai
from google.genai import types

# MCL Packages
from .document import RagDocument, DocumentSource

'''
WIKI EMBEDDER CLASS

This class embeds and indexes offline document chunks.
'''

class MCL_WikiEmbedder():

	# Class Constructor
	def __init__(self, 
		client: genai.Client,
		dataDirectory: str,
		embeddingModelName: str,
		embeddingDimension: int
	):

		# Input Validation
		if (client is None):
			raise ValueError("MCLabs Wiki Embedder requires Google GenAI Client object to be provided!")
		if ((dataDirectory is None) or (dataDirectory.strip() == "")):
			raise ValueError("MCLabs Wiki Embedder requires data directory to be provided!")
		if ((embeddingModelName is None) or (embeddingModelName.strip() == "")):
			raise ValueError("MCLabs Wiki Embedder requires embedding model name to be provided!")
		if (embeddingDimension is None):
			raise ValueError("MCLabs Wiki Embedder requires embedding dimension to be provided!")
		self.client: genai.Client = client
		self.dataDirectory: str = dataDirectory
		self.embeddingModelName: str = embeddingModelName
		self.embeddingDimension: int = embeddingDimension

		# Embeddings folder path
		self.PATH_EMBEDDINGS = os.path.join(self.dataDirectory, 'embeddings/')
		os.makedirs(self.PATH_EMBEDDINGS, exist_ok=True)

		# Make index and document list
		self.index = faiss.IndexFlatIP(self.embeddingDimension)
		self.documents = []

		# Log creation
		self.logger = logging.getLogger(__name__)
		self.logger.info(f"New WikiEmbedder instance created!")

	def embedDocumentBatches(
		self,
		batches: Iterable[Iterable[tuple[str, list[str]]]],
		source: DocumentSource,
		raw_weight: float = 1.0,
	) -> None:
		"""Embed and index batches of titled chunks from any source."""

		for batch in batches:
			batchEmbeddings = []
			batchDocuments = []
			for title, chunks in batch:
				if not chunks:
					continue

				embeddings = self.embedChunks(chunks)
				if len(embeddings) != len(chunks):
					raise ValueError(f"Embedding count does not match chunk count for {title!r}")

				batchEmbeddings.extend(embeddings)
				batchDocuments.extend(
					RagDocument(title=title, content=chunk, source=source, scale=raw_weight)
					for chunk in chunks
				)

			if batchEmbeddings:
				embeddingsMatrix = np.vstack(batchEmbeddings).astype("float32")
				faiss.normalize_L2(embeddingsMatrix)
				self.index.add(embeddingsMatrix)  # type: ignore
				self.documents.extend(batchDocuments)

		self.logger.info(f"FAISS index has {self.index.ntotal} vectors")

	# Function to load, chunk, embed, and index help questions
	def fetchAndEmbedHelpQuestions(self, helpQuestionsFilePath: str, raw_weight=1.0):

		# Load help questions from file
		with open(helpQuestionsFilePath, "r") as helpQuestionFile:
			helpQuestionList = [line.strip() for line in helpQuestionFile]

		# Every two rows -> Q&A  pair -> combine into single chunk
		helpQuestionPairs = []
		for line in helpQuestionList:

			# Remove the log timestamp if present
			try:
				if line.startswith("[") and "] " in line:
					line = line.split("] ", 1)[1]

				# Get the question, answer, and timestamp
				doctime, question, answer = line.split("|||")
			except Exception as e:
				self.logger.error(f"Exception `{e}` occured while parsing help question line: {line}. Skipping!")
				continue
			
			# Determine if the doc has old unix (no period) or new unix (has period)
			try:
				if "." in doctime:
					# New format with period, in common unix timestamp format
					doc_timestamp = float(doctime)
				else:
					doc_timestamp = float(doctime) / 1000.0
			except Exception as e:
				self.logger.error(f"Exception `{e}` occured while parsing timestamp in help question line: {line}. Skipping!")
				continue

			# Remove the answer prefix if present
			helpQuestionPairs.append((doc_timestamp, question, answer))

		# Turn Q&A pairs into chunks with a readable date header
		chunks = []
		for t, q, a in helpQuestionPairs:
			readable_date = datetime.datetime.fromtimestamp(t).date().isoformat()
			chunks.append(f"T: {readable_date}\nQ: {q}\nA: {a}")

		# Embed the chunks in batches of 100 (gemini limit)
		embeddings = []
		for i in range(0, len(chunks), 100):
			embeddings.extend(self.embedChunks(chunks[i:i+100]))

		# Add to FAISS index
		embeddingsMatrix = np.vstack(embeddings).astype('float32')
		faiss.normalize_L2(embeddingsMatrix)
		self.index.add(embeddingsMatrix)  # type: ignore

		# Add to documents with title "Help Question", source HelpQuestion, and date
		for (t, q, a), chunk in zip(helpQuestionPairs, chunks):
			self.documents.append(
				RagDocument(
					title="Help Question",
					content=chunk,
					source=DocumentSource.HELP_QUESTION,
					date=t,
					scale=raw_weight
				)
			)
		self.logger.info(f"Added {len(chunks)} help questions to the index and documents!")

	# Function to load, embed, and index semantic cache questions
	def fetchAndEmbedSemanticCache(self, raw_cache_filename: str = "semantic_cache_raw.json"):
		
		# Path to raw cache file
		raw_cache_path = os.path.join(self.dataDirectory, raw_cache_filename)
		if not os.path.exists(raw_cache_path):
			raise FileNotFoundError(f"Semantic cache raw file not found at: {raw_cache_path}")

		# Load raw Q&A pairs
		with open(raw_cache_path, "r", encoding="utf-8") as f:
			raw_data = json.load(f)

		if not raw_data:
			self.logger.warning(f"Semantic cache file {raw_cache_path} is empty. Skipping cache build.")
			return

		# Extract questions and answers
		questions = [item["question"] for item in raw_data]

		# Generate embeddings for the questions
		self.logger.info(f"Generating embeddings for {len(questions)} semantic cache questions...")
		embeddings = []
		for i in range(0, len(questions), 100):
			batch_questions = questions[i:i+100]
			embeddings.extend(self.embedChunks(batch_questions))

		# Add to FAISS index (using a separate index instance to avoid mixing with wiki)
		cache_index = faiss.IndexFlatIP(self.embeddingDimension)
		embeddingsMatrix = np.vstack(embeddings).astype('float32')
		faiss.normalize_L2(embeddingsMatrix)
		cache_index.add(embeddingsMatrix)  # type: ignore

		# Save semantic cache index to disk
		faiss.write_index(cache_index, f"{self.PATH_EMBEDDINGS}semantic_cache.index")

		# Construct RagDocument objects for the cache entries
		cache_documents = [
			RagDocument(
				title=item["question"],
				content=item["answer"],
				source=DocumentSource.SEMANTIC_CACHE,
				date=None,
				scale=1.0
			)
			for item in raw_data
		]

		# Save semantic cache answers mapping to disk
		answers_path = f"{self.PATH_EMBEDDINGS}semantic_cache_answers.json"
		with open(answers_path, "w", encoding="utf-8") as f:
			json.dump([doc.model_dump() for doc in cache_documents], f, indent=2)

		self.logger.info(f"Successfully built and saved semantic cache with {len(raw_data)} items!")

	# Save the FAISS index and documents to disk
	def saveIndexAndDocuments(self):
		# Save the index and documents for later use
		faiss.write_index(self.index, f"{self.PATH_EMBEDDINGS}wiki.index")
		
		# Save documents to JSON
		json_path = f"{self.PATH_EMBEDDINGS}wiki_docs.json"
		with open(json_path, "w", encoding="utf-8") as f:
			json.dump([doc.model_dump() for doc in self.documents], f, indent=2)
		self.logger.info(f"Saved index and {len(self.documents)} documents to disk as JSON")

	# Embed text chunk using Gemini API
	def embedChunks(self, chunks: list[str]) -> list[np.ndarray]:
		
		# Make embedding request and return as numpy array
		response = self.client.models.embed_content(
			model=self.embeddingModelName,
			contents=chunks,
			config=types.EmbedContentConfig(
				task_type="RETRIEVAL_DOCUMENT",
				output_dimensionality=self.embeddingDimension
			)
		)
		if not response.embeddings:
			return []
		return [np.array(documentEmbedding.values) for documentEmbedding in response.embeddings]
