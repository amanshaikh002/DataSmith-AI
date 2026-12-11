from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.routes import router
from .api.trace_routes import router as trace_router
from .config import settings

app = FastAPI(title="Data-Smith AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
app.include_router(trace_router)

# Serve React build in production
# Docker layout: WORKDIR=/app, app code at /app/app/, static at /app/static/
# __file__ = /app/app/main.py → .parent.parent = /app → /app/static
static_dir = Path(__file__).parent.parent / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")
