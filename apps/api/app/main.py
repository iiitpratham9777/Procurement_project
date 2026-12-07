from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

from app import __version__
from app.api.v1 import (
    ai_observability as obs_r,
)
from app.api.v1 import (
    approvals as ap_r,
)
from app.api.v1 import (
    auth as auth_router,
)
from app.api.v1 import (
    documents as docs_r,
)
from app.api.v1 import (
    purchase_orders as po_r,
)
from app.api.v1 import (
    purchase_requests as pr_r,
)
from app.api.v1 import (
    suppliers as sup_r,
)
from app.api.v1 import (
    workflows as wf_r,
)
from app.core.config import get_settings
from app.core.errors import app_error_handler
from app.core.exceptions import AppError
from app.core.health import router as health_router
from app.core.logging import configure_logging, get_logger

settings = get_settings()
configure_logging(settings.log_level)
log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("app.startup", version=__version__, env=settings.app_env)
    yield
    log.info("app.shutdown")


app = FastAPI(
    title="Procurement AI API",
    version=__version__,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Secure-by-default CORS: tighten per-env in later phases.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log.exception("request.unhandled", request_id=request_id, path=request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL",
                    "message": "Internal error",
                    "request_id": request_id,
                }
            },
        )
    elapsed_ms = (time.perf_counter() - start) * 1000
    response.headers["x-request-id"] = request_id
    log.info(
        "request.done",
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        elapsed_ms=round(elapsed_ms, 2),
    )
    return response


app.add_exception_handler(AppError, app_error_handler)

app.include_router(health_router)
app.include_router(auth_router.router, prefix="/api/v1")
app.include_router(pr_r.router, prefix="/api/v1")
app.include_router(sup_r.router, prefix="/api/v1")
app.include_router(docs_r.router, prefix="/api/v1")
app.include_router(wf_r.router, prefix="/api/v1")
app.include_router(ap_r.router, prefix="/api/v1")
app.include_router(po_r.router, prefix="/api/v1")
app.include_router(obs_r.router, prefix="/api/v1")


@app.get("/")
async def root():
    return {"name": "procurement-api", "version": __version__}
