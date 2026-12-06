from pydantic import Field
from pydantic_settings import BaseSettings


class RagSettings(BaseSettings):
    """RAG Runtime Settings

    Reads backend retrieval and generation settings from the environment.

    Attributes:
        config_ai (bool): Enables RAG when a Gemini API key is configured. Defaults to True.
        google_gemini_api_key (str | None): Gemini API credential. Defaults to None.
        google_gemini_model (str | None): Gemini generation model. Required when RAG starts.
        google_embedding_model (str | None): Query embedding model. Must match the stored index.
        google_embedding_dimensions (int | None): Query embedding dimensions. Must match the stored index.
        railway_data_directory (str): Directory containing the embeddings directory. Defaults to data.
        rag_hp_sourcescale_wiki (float): Wiki result score multiplier. Defaults to 1.0.
        rag_hp_sourcescale_faq (float): Help Q&A result score multiplier. Defaults to 1.0.
        rag_hp_recencyhalflife (float): Recency score half-life in days. Defaults to 90.
        rag_hp_seasonboost (float): Current-season help Q&A score multiplier. Defaults to 1.1.
        rag_hp_semantic_cache_threshold (float | None): Minimum semantic-cache match score.
            Required when RAG starts.
    """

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
