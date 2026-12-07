from fastapi import FastAPI

from .network.lifecycle import lifespan
from .network.limiter import installRateLimiter
from .routes import router

app = FastAPI(lifespan=lifespan, openapi_url=None)
installRateLimiter(app)
app.include_router(router)
