from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.rag.config import RagSettings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = RagSettings()
    if not settings.config_ai or not settings.google_gemini_api_key:
        yield
        return

    from google import genai

    from backend.rag.docloader import MCL_WikiDocLoader
    from backend.rag.document import DocumentSource
    from backend.rag.rag import MCL_WikiRag

    if (
        not settings.google_gemini_model
        or not settings.google_embedding_model
        or settings.google_embedding_dimensions is None
        or settings.rag_hp_semantic_cache_threshold is None
    ):
        raise ValueError(
            "RAG requires GOOGLE_GEMINI_MODEL, GOOGLE_EMBEDDING_MODEL, "
            "GOOGLE_EMBEDDING_DIMENSIONS, and RAG_HP_SEMANTIC_CACHE_THRESHOLD."
        )

    loader = MCL_WikiDocLoader(
        dataDirectory=settings.railway_data_directory,
        embeddingDimension=settings.google_embedding_dimensions,
    )
    loader.loadIndexAndDocuments()

    with genai.Client(api_key=settings.google_gemini_api_key) as client:
        app.state.InstanceRag = MCL_WikiRag(
            client=client,
            docLoader=loader,
            generationModelName=settings.google_gemini_model,
            embeddingModelName=settings.google_embedding_model,
            embeddingDimension=settings.google_embedding_dimensions,
            dynamicSourceScale={
                DocumentSource.WIKI: settings.rag_hp_sourcescale_wiki,
                DocumentSource.HELP_QUESTION: settings.rag_hp_sourcescale_faq,
            },
            dynamicTimeScale={
                "recency": settings.rag_hp_recencyhalflife,
                "season": settings.rag_hp_seasonboost,
            },
            cacheThreshold=settings.rag_hp_semantic_cache_threshold,
        )
        try:
            yield
        finally:
            del app.state.InstanceRag


app = FastAPI(lifespan=lifespan, openapi_url=None)


@app.get("/")
async def health_check():
    return {"status": "ok"}
