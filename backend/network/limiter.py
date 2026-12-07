from slowapi.errors import RateLimitExceeded
from fastapi import FastAPI, Request, Response
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from slowapi import Limiter, _rate_limit_exceeded_handler

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["60/minute"],
    key_style="endpoint",
    headers_enabled=True,
)


def rateLimitExceeded(request: Request, exc: RateLimitExceeded) -> Response:
    return _rate_limit_exceeded_handler(request, exc)


def installRateLimiter(app: FastAPI) -> None:
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)
    app.exception_handler(RateLimitExceeded)(rateLimitExceeded)
