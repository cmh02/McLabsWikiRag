"""Document metadata written to the backend's JSON index artifacts."""

from enum import Enum

from pydantic import BaseModel, Field


class DocumentSource(str, Enum):
	"""Source values understood by the backend's index loader."""

	WIKI = "Wiki"
	HELP_QUESTION = "HelpQuestion"
	SEMANTIC_CACHE = "SemanticCache"


class RagDocument(BaseModel):
	"""A single document in the persisted index format."""

	title: str | None = None
	content: str
	source: DocumentSource
	date: float | None = None
	scale: float = Field(default=1.0, ge=0.0)
