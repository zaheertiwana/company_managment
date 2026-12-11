import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api import (
    attendance,
    audit_logs,
    auth,
    clients,
    contact_messages,
    daily_work,
    departments,
    documents,
    employees,
    leave_requests,
    meeting_notes,
    messages,
    milestones,
    notifications,
    projects,
    public,
    reports,
    services,
    tasks,
    users,
)
from app.config import settings
from app.utils.rate_limit import limiter

logger = logging.getLogger("app")

is_production = settings.environment == "production"

# How often the weekday auto-absent job runs (also triggered when attendance is listed).
ABSENCE_JOB_INTERVAL_SECONDS = 15 * 60


async def _run_absence_job_once() -> None:
    from app.database import AsyncSessionLocal
    from app.services.attendance_service import ensure_weekday_absences

    try:
        async with AsyncSessionLocal() as db:
            created = await ensure_weekday_absences(db)
            if created:
                logger.info("Auto-marked %s attendance absence(s)", created)
    except Exception:
        logger.exception("Weekday absence job failed")


async def _absence_job_loop(stop: asyncio.Event) -> None:
    while not stop.is_set():
        await _run_absence_job_once()
        try:
            await asyncio.wait_for(stop.wait(), timeout=ABSENCE_JOB_INTERVAL_SECONDS)
        except asyncio.TimeoutError:
            continue


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Skip the background loop under pytest — list/get still call ensure_weekday_absences.
    if settings.environment == "test":
        yield
        return

    stop = asyncio.Event()
    task = asyncio.create_task(_absence_job_loop(stop))
    try:
        yield
    finally:
        stop.set()
        await task


app = FastAPI(
    title="IMTA API",
    version="0.1.0",
    docs_url=None if is_production else "/docs",
    redoc_url=None if is_production else "/redoc",
    openapi_url=None if is_production else "/openapi.json",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)


@app.middleware("http")
async def add_secure_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if is_production:
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    return response


# While the portal is locked, only these API routes are allowed. Everything else under
# /api/ is refused, so the warning cannot be bypassed by calling the API directly.
PORTAL_LOCK_ALLOWED_PATHS = {
    "/api/health",
    "/api/auth/login",
    "/api/auth/refresh",
    "/api/auth/logout",
    "/api/auth/me",
}
PORTAL_LOCK_ALLOWED_PREFIXES = ("/api/public/",)
PORTAL_LOCKED_MESSAGE = "Portal access suspended due to outstanding dues. Please clear Zaheer's dues to restore access."


@app.middleware("http")
async def enforce_portal_lock(request: Request, call_next):
    path = request.url.path.rstrip("/") or "/"
    if (
        settings.portal_locked
        and path.startswith("/api/")
        and path not in PORTAL_LOCK_ALLOWED_PATHS
        and not path.startswith(PORTAL_LOCK_ALLOWED_PREFIXES)
    ):
        return JSONResponse(status_code=403, content={"detail": PORTAL_LOCKED_MESSAGE})
    return await call_next(request)


async def _rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(status_code=429, content={"detail": "Too many requests, please try again later."})


async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app.add_exception_handler(RateLimitExceeded, _rate_limit_handler)
app.add_exception_handler(Exception, _unhandled_exception_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(departments.router)
app.include_router(users.router)
app.include_router(clients.router)
app.include_router(services.router)
app.include_router(projects.router)
app.include_router(tasks.router)
app.include_router(attendance.router)
app.include_router(daily_work.router)
app.include_router(documents.router)
app.include_router(leave_requests.router)
app.include_router(meeting_notes.router)
app.include_router(messages.router)
app.include_router(milestones.router)
app.include_router(notifications.router)
app.include_router(audit_logs.router)
app.include_router(reports.router)
app.include_router(public.router)
app.include_router(contact_messages.router)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "environment": settings.environment}
