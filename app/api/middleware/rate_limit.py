"""In-memory sliding-window rate limiter middleware.

Limits requests per API key to `max_requests` per `window_seconds`.
For production, replace with Redis-based implementation.
"""

import time
from collections import defaultdict

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limit by X-API-Key header using a sliding window."""

    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        # key → list of timestamps
        self._requests: dict[str, list[float]] = defaultdict(list)

    def _cleanup(self, key: str, now: float) -> None:
        """Remove expired timestamps from the window."""
        cutoff = now - self.window_seconds
        self._requests[key] = [
            ts for ts in self._requests[key] if ts > cutoff
        ]

    async def dispatch(self, request: Request, call_next) -> Response:
        api_key = request.headers.get("x-api-key")
        if not api_key:
            # No API key → let the auth dependency handle rejection
            return await call_next(request)

        now = time.time()
        self._cleanup(api_key, now)

        if len(self._requests[api_key]) >= self.max_requests:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Try again later."},
                headers={
                    "Retry-After": str(self.window_seconds),
                    "X-RateLimit-Limit": str(self.max_requests),
                    "X-RateLimit-Remaining": "0",
                },
            )

        self._requests[api_key].append(now)
        remaining = self.max_requests - len(self._requests[api_key])

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
