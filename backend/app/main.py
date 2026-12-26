"""FastAPI application entry point for FinBase AI Customer Support Assistant."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException
import logging

from app.config import settings
from app.routes.chat import router as chat_router
from app.services.vector_store import auto_reindex_on_startup
from app.services.llm_service import LLMUnavailableError

DATA_DIR = __import__("pathlib").Path(__file__).resolve().parents[2] / "data"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle."""
    try:
        auto_reindex_on_startup(DATA_DIR)
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Auto-reindex failed: {e}")
    yield


app = FastAPI(
    title="FinBase AI Customer Support Assistant",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)


@app.get("/")
def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "FinBase AI Customer Support Assistant"}


# FIX 4 — Global exception handler for LLMUnavailableError
@app.exception_handler(LLMUnavailableError)
async def llm_unavailable_handler(request: Request, exc: LLMUnavailableError):
    """Handle LLM unavailable errors with 503 and clean message."""
    return JSONResponse(
        status_code=503,
        content={"detail": "The assistant is temporarily unavailable. Please try again in a moment."},
    )


# FIX 4 — Global exception handler for uncaught exceptions
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle any uncaught exception — log full traceback, return generic 500."""
    logger = logging.getLogger(__name__)
    logger.exception(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal error occurred. Please try again later."},
    )