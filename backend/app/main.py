"""
FastAPI Application Entry Point.
Initializes local storage directories, creates MySQL tables on startup,
mounts static files (for PDFs and extracted figure PNGs), and registers routers.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database.connection import Base, engine
from app.routers import chat, papers


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup & shutdown lifecycle handler."""
    # Ensure local storage folders exist
    settings.ensure_directories()
    # Automatically create MySQL tables if they don't exist yet
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Multimodal Research Paper RAG API",
    description="Local-first Multimodal RAG backend powered by Unstructured, Gemini, ChromaDB, and MySQL.",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow the Next.js frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure directories exist before mounting StaticFiles
settings.ensure_directories()
app.mount("/static", StaticFiles(directory=str(settings.storage_dir)), name="static")

# Register API routers
app.include_router(papers.router)
app.include_router(chat.router)


@app.get("/health")
def health_check():
    """Simple health check endpoint."""
    return {"status": "ok"}
