import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.logger import logger
from app.routers import auth, commits, issues, pulls, repos

settings = get_settings()

# ── App initialisation ─────────────────────────────────────────────────────────
app = FastAPI(
    title="GitHub Cloud Connector",
    description=(
        "A cloud connector for GitHub that supports OAuth 2.0 authentication "
        "and exposes endpoints to manage repositories, issues, pull requests, and commits."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ───────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request logging middleware ─────────────────────────────────────────────────
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.perf_counter()
    logger.info(
        "Incoming request | method=%s | path=%s | client=%s",
        request.method,
        request.url.path,
        request.client.host if request.client else "unknown",
    )
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start_time) * 1000
    logger.info(
        "Request completed | method=%s | path=%s | status=%d | duration=%.2fms",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


# ── Global exception handler ───────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(
        "Unhandled exception | method=%s | path=%s | error=%s",
        request.method, request.url.path, str(exc),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred. Please try again later."},
    )


# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(repos.router)
app.include_router(issues.router)
app.include_router(pulls.router)
app.include_router(commits.router)


# ── Health check ───────────────────────────────────────────────────────────────
@app.get("/health", tags=["Health"])
async def health_check():
    logger.debug("Health check endpoint hit")
    return {"status": "ok", "environment": settings.app_env}


# ── Root ───────────────────────────────────────────────────────────────────────
@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "GitHub Cloud Connector API",
        "docs": "/docs",
        "health": "/health",
        "login": "/auth/login",
    }


logger.info(
    "GitHub Cloud Connector started | env=%s | log_level=%s",
    settings.app_env, settings.log_level,
)
