from __future__ import annotations

import time
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from calendar_core.config import Settings

Handler = Callable[[Request], Awaitable[Response]]

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
PUBLIC_PATHS = {"/healthz", "/readyz", "/api/v1/config"}


def client_ip(request: Request, settings: Settings) -> str:
    if settings.trust_proxy:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
    return request.client.host if request.client else "unknown"


class BodyLimitMiddleware(BaseHTTPMiddleware):
    """Reject requests that advertise a body larger than the configured limit."""

    def __init__(self, app, max_bytes: int) -> None:
        super().__init__(app)
        self.max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next: Handler) -> Response:
        # Content-Length is enforced below; chunked bodies would bypass it, so
        # they are refused. nginx buffers request bodies and sends a length.
        if request.headers.get("transfer-encoding", "").lower() == "chunked":
            return JSONResponse(
                {"detail": "Требуется заголовок Content-Length"},
                status_code=status.HTTP_411_LENGTH_REQUIRED,
            )

        content_length = request.headers.get("content-length")
        if content_length:
            try:
                length = int(content_length)
            except ValueError:
                return JSONResponse(
                    {"detail": "Некорректный Content-Length"}, status_code=400
                )
            if length > self.max_bytes:
                return JSONResponse(
                    {"detail": "Слишком большой запрос"},
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                )
        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Small in-process sliding-window limiter.

    It protects a single instance without external dependencies. For a
    multi-replica deployment put a shared limiter (or Redis) in front; the
    service still keeps working and limits each replica independently.
    """

    def __init__(
        self,
        app,
        *,
        settings: Settings,
    ) -> None:
        super().__init__(app)
        self.enabled = settings.rate_limit_enabled
        self.general = settings.rate_limit_rpm
        self.auth = settings.rate_limit_auth_rpm
        self.write = settings.rate_limit_write_rpm
        self.trust_proxy = settings.trust_proxy
        self.settings = settings
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def _bucket(self, request: Request, ip: str) -> tuple[str, int]:
        path = request.url.path
        if path in PUBLIC_PATHS:
            return "", 0
        if "/auth/" in path:
            return f"auth:{ip}", self.auth
        if request.method not in SAFE_METHODS:
            return f"write:{ip}", self.write
        return f"read:{ip}", self.general

    async def dispatch(self, request: Request, call_next: Handler) -> Response:
        if self.enabled:
            ip = client_ip(request, self.settings)
            key, limit = self._bucket(request, ip)
            if limit:
                now = time.monotonic()
                hits = self._hits[key]
                while hits and now - hits[0] >= 60:
                    hits.popleft()
                if len(hits) >= limit:
                    retry_after = max(1, int(60 - (now - hits[0])))
                    return JSONResponse(
                        {"detail": "Слишком много запросов, попробуйте позже"},
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        headers={"Retry-After": str(retry_after)},
                    )
                hits.append(now)
                if len(self._hits) > 10_000:
                    self._hits.clear()
        return await call_next(request)


class CsrfMiddleware(BaseHTTPMiddleware):
    """Origin + custom-header checks for cookie-authenticated mutations."""

    def __init__(self, app, *, settings: Settings) -> None:
        super().__init__(app)
        self.enabled = settings.csrf_protection
        self.allowed_origins = set(settings.allowed_origins_list)

    async def dispatch(self, request: Request, call_next: Handler) -> Response:
        if self.enabled and request.method not in SAFE_METHODS:
            origin = request.headers.get("origin")
            if origin and origin.rstrip("/") not in self.allowed_origins:
                return JSONResponse(
                    {"detail": "Запрос с недопустимого источника"},
                    status_code=status.HTTP_403_FORBIDDEN,
                )
            has_session = request.cookies.get("sid") is not None
            if has_session and request.headers.get("x-requested-with") != "calendar":
                return JSONResponse(
                    {"detail": "CSRF-проверка не пройдена"},
                    status_code=status.HTTP_403_FORBIDDEN,
                )
        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Handler) -> Response:
        response = await call_next(request)
        headers = {
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
            "Cross-Origin-Resource-Policy": "same-origin",
        }
        if request.url.path.startswith("/api/"):
            headers["Cache-Control"] = "no-store"
        for key, value in headers.items():
            response.headers.setdefault(key, value)
        return response


def install_middleware(app, settings: Settings) -> None:
    # Starlette executes the most recently added middleware first.
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CsrfMiddleware,
        settings=settings,
    )
    app.add_middleware(RateLimitMiddleware, settings=settings)
    app.add_middleware(BodyLimitMiddleware, max_bytes=settings.max_request_bytes)
