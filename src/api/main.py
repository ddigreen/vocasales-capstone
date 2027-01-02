"""API Service entry point: uvicorn api.main:create_app --factory (with PYTHONPATH=src)."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from common.config import Settings, load_settings
from common.db import migrate
from common.storage import LocalObjectStorage

from .analytics.routes import router as analytics_router
from .auth.routes import router as auth_router
from .import_.routes import router as import_router
from .retention.routes import router as retention_router
from .review.calls import router as calls_router
from .review.findings import router as findings_router
from .upload.routes import router as upload_router

CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; "
       "base-uri 'none'; form-action 'self'")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        migrate(settings.database_url)
        with ConnectionPool(settings.database_url, min_size=1, max_size=10, kwargs={"row_factory": dict_row}) as pool:
            app.state.pool = pool
            yield

    app = FastAPI(title="VocaSales API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.storage = LocalObjectStorage(settings.storage_dir)

    @app.middleware("http")
    async def protect(request: Request, call_next):
        # Another site cannot add this header to a form, so it cannot act with the user's cookie (CSRF).
        if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("x-requested-with") != "vocasales":
            return JSONResponse({"detail": {"code": "missing_header", "message": "The request was not sent by VocaSales."}}, 403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        if not request.url.path.startswith(("/docs", "/openapi")):
            response.headers["Content-Security-Policy"] = CSP
        return response

    @app.get("/api/health")
    def health() -> dict:
        with app.state.pool.connection() as conn:
            conn.execute("SELECT 1")
        return {"status": "ok"}

    for router in (auth_router, import_router, upload_router, calls_router, findings_router, analytics_router,
                   retention_router):
        app.include_router(router)
    if settings.web_dist.exists():
        app.mount("/", StaticFiles(directory=settings.web_dist, html=True), name="web")
    return app
