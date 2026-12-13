"""Security headers, throttling and basic bot filtering."""
import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.config import RATE_LIMITS

HEADERS = {
    "X-Frame-Options": "DENY",            # clickjacking
    "X-Content-Type-Options": "nosniff",  # MIME sniffing
    "Content-Security-Policy": (          # script injection
        "default-src 'self'; object-src 'none'; base-uri 'none'; "
        "frame-ancestors 'none'; form-action 'self'"
    ),
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Strict-Transport-Security": "max-age=31536000",
}

BOT_AGENTS = ("curl", "wget", "python-requests", "scrapy", "httpclient", "go-http-client")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers.update(HEADERS)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response


class RateLimiter:
    def __init__(self):
        self.hits = defaultdict(deque)

    def allow(self, ip, bucket):
        limit, window = RATE_LIMITS[bucket]
        now = time.monotonic()
        if len(self.hits) > 10_000:  # stop the table growing forever
            self.hits.clear()
        hits = self.hits[(ip, bucket)]
        while hits and hits[0] <= now - window:
            hits.popleft()
        if len(hits) >= limit:
            return False
        hits.append(now)
        return True


limiter = RateLimiter()


class ProtectionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        path = request.url.path
        if path.startswith("/api/"):
            # Stops only simple scripts: a User-Agent can be faked.
            agent = request.headers.get("user-agent", "").lower()
            if not agent or any(bot in agent for bot in BOT_AGENTS):
                return JSONResponse({"detail": "Automated clients are not allowed."}, 403)

        bucket = {"/api/upload": "upload", "/api/search": "search"}.get(path, "other")
        ip = request.client.host if request.client else "unknown"
        if not limiter.allow(ip, bucket):
            return JSONResponse(
                {"detail": "Too many requests. Try again later."}, 429,
                headers={"Retry-After": str(RATE_LIMITS[bucket][1])},
            )
        return await call_next(request)
