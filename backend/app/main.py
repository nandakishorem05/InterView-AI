"""FastAPI entrypoint for INTERVIEWMATE AI."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    routes_documents,
    routes_health,
    routes_interview,
    routes_reports,
    routes_sessions,
    routes_voice,
)
from app.config import settings
from app.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_directories()
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    description=settings.app_tagline,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_health.router)
app.include_router(routes_documents.router)
app.include_router(routes_interview.router)
app.include_router(routes_reports.router)
app.include_router(routes_sessions.router)
app.include_router(routes_voice.router)


@app.api_route("/", methods=["GET", "HEAD"], tags=["Health & Local AI"])
def root_status():
    """Root status endpoint supporting GET and HEAD uptime checks."""
    return {"status": "ok", "app_name": settings.app_name, "tagline": settings.app_tagline}
