from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from app.config import SECRET_KEY
from app.security import verify_signature, validate_timestamp
from app.services.analyzer import analyze_content
from app.services.recommendation import generate_recommendation
from app.telegram.bot import start_polling_background


# ═══════════════════════════════════════════════════════════════════
# HMAC-SHA256 MIDDLEWARE
# ═══════════════════════════════════════════════════════════════════

# Routes that don't require HMAC authentication
PUBLIC_PATHS = {"/", "/health", "/docs", "/openapi.json", "/redoc"}


class HMACAuthMiddleware(BaseHTTPMiddleware):
    """
    HMAC-SHA256 Signature Validation Middleware.

    Every protected request must include:
      - x-signature: HMAC_SHA256(SECRET_KEY, timestamp + request_body)
      - x-timestamp: Unix timestamp (within 60s window)

    No static API tokens.
    """

    async def dispatch(self, request: Request, call_next):
        # Skip auth for public routes and non-POST methods
        if request.url.path in PUBLIC_PATHS or request.method == "GET":
            return await call_next(request)

        # Extract headers
        x_timestamp = request.headers.get("x-timestamp")
        x_signature = request.headers.get("x-signature")

        if not x_timestamp or not x_signature:
            return self._error(401, "Missing x-timestamp or x-signature headers")

        # Validate timestamp (reject if older than 60 seconds)
        if not validate_timestamp(x_timestamp):
            return self._error(401, "Expired request — timestamp older than 60 seconds")

        # Read raw body for signature verification
        body_bytes = await request.body()
        body_str = body_bytes.decode("utf-8")

        # Signature payload = timestamp + request_body
        signature_payload = str(x_timestamp) + body_str

        # Verify HMAC-SHA256 signature
        if not verify_signature(SECRET_KEY, signature_payload, x_signature):
            return self._error(403, "Invalid signature — HMAC verification failed")

        return await call_next(request)

    @staticmethod
    def _error(status_code: int, detail: str):
        from starlette.responses import JSONResponse
        return JSONResponse(
            status_code=status_code,
            content={"detail": detail}
        )


# ═══════════════════════════════════════════════════════════════════
# APP INITIALIZATION
# ═══════════════════════════════════════════════════════════════════

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start Telegram bot polling when the server starts."""
    start_polling_background()
    yield


app = FastAPI(
    title="DeadNet",
    description="Content risk analysis API with HMAC-SHA256 security",
    version="0.3.0",
    lifespan=lifespan,
)

# Register HMAC middleware
app.add_middleware(HMACAuthMiddleware)


# ═══════════════════════════════════════════════════════════════════
# PUBLIC ROUTES
# ═══════════════════════════════════════════════════════════════════

@app.get("/")
async def root():
    return {
        "name": "DeadNet",
        "version": "0.3.0",
        "status": "online",
        "auth": "HMAC-SHA256",
        "endpoints": {
            "analyze": "POST /analyze (HMAC protected)",
            "docs": "GET /docs",
            "health": "GET /health",
        },
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


# ═══════════════════════════════════════════════════════════════════
# PROTECTED ROUTES (HMAC validated by middleware)
# ═══════════════════════════════════════════════════════════════════

@app.post("/analyze")
async def analyze(request: Request):
    """
    Analyze a URL for threats.

    Required headers:
      x-timestamp: Unix timestamp
      x-signature: HMAC_SHA256(SECRET_KEY, timestamp + request_body)

    Body: {"url": "https://example.com"}
    """
    body = await request.json()
    url = body.get("url")

    if not url:
        raise HTTPException(status_code=400, detail="URL required")

    result = analyze_content(url)
    recommendation = generate_recommendation(result["final_score"])

    result["recommendation"] = recommendation

    return result
