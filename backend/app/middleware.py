import logging
import time
import uuid
from collections import defaultdict, deque
from app.core.config import Settings

logger = logging.getLogger("app.requests")


class RequestLoggingMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start = time.perf_counter()
        request_id = str(uuid.uuid4())
        
        # Modify headers to inject X-Request-ID if not present
        headers = list(scope.get("headers", []))
        has_id = False
        for k, v in headers:
            if k.lower() == b"x-request-id":
                request_id = v.decode()
                has_id = True
                break
        if not has_id:
            headers.append((b"x-request-id", request_id.encode()))
            scope["headers"] = headers

        status_code = [500]

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status_code[0] = message["status"]
                resp_headers = list(message.get("headers", []))
                resp_headers.append((b"x-request-id", request_id.encode()))
                message["headers"] = resp_headers
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            client = scope.get("client", [None])[0]
            logger.info(
                "request completed",
                extra={
                    "request_id": request_id,
                    "method": scope.get("method"),
                    "path": scope.get("path"),
                    "status_code": status_code[0],
                    "duration_ms": duration_ms,
                    "client": client,
                },
            )


class RateLimitMiddleware:
    def __init__(self, app, settings: Settings) -> None:
        self.app = app
        self.settings = settings
        self.requests: dict[str, deque[float]] = defaultdict(deque)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        if path in {"/health", "/"}:
            await self.app(scope, receive, send)
            return

        limit = self.settings.rate_limit_per_minute
        if limit <= 0:
            await self.app(scope, receive, send)
            return

        # Extract client IP and API key
        headers = dict(scope.get("headers", []))
        identity = headers.get(b"x-api-key", b"").decode()
        if not identity:
            client = scope.get("client", [None])
            identity = client[0] if client else None
        identity = identity or "anonymous"

        now = time.time()
        bucket = self.requests[identity]
        while bucket and now - bucket[0] > 60:
            bucket.popleft()
        if len(bucket) >= limit:
            await send({
                "type": "http.response.start",
                "status": 429,
                "headers": [(b"content-type", b"application/json")],
            })
            await send({
                "type": "http.response.body",
                "body": b'{"detail":"Rate limit exceeded."}',
            })
            return

        bucket.append(now)
        await self.app(scope, receive, send)
