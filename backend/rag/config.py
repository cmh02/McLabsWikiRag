from pydantic import Field
from pydantic_settings import BaseSettings


class RagSettings(BaseSettings):
    config_ai: bool = Field(default=True, alias="CONFIG_AI")
    google_gemini_api_key: str | None = Field(default=None, alias="GOOGLE_GEMINI_API_KEY")
    google_gemini_model: str | None = Field(default=None, alias="GOOGLE_GEMINI_MODEL")
    google_embedding_model: str | None = Field(default=None, alias="GOOGLE_EMBEDDING_MODEL")
    google_embedding_dimensions: int | None = Field(default=None, alias="GOOGLE_EMBEDDING_DIMENSIONS")
    railway_data_directory: str = Field(default="data", alias="RAILWAY_DATA_DIRECTORY")

    rag_hp_sourcescale_wiki: float = Field(default=1.0, alias="RAG_HP_SOURCESCALE_WIKI")
    rag_hp_sourcescale_faq: float = Field(default=1.0, alias="RAG_HP_SOURCESCALE_FAQ")
    rag_hp_recencyhalflife: float = Field(default=90.0, alias="RAG_HP_RECENCYHALFLIFE")
    rag_hp_seasonboost: float = Field(default=1.1, alias="RAG_HP_SEASONBOOST")
    rag_hp_semantic_cache_threshold: float | None = Field(
        default=None, alias="RAG_HP_SEMANTIC_CACHE_THRESHOLD"
    )
