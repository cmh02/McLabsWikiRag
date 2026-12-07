from fastapi import FastAPI
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Manage API startup and shutdown without initializing RAG.

    Args:
        _app: The FastAPI application, currently unused.

    Yields:
        Control to FastAPI while the application serves requests.
    """
    yield
