"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes.chat import router as chat_router
from app.services.vector_store import auto_reindex_on_startup

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle."""
    try:
        auto_reindex_on_startup(DATA_DIR)
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Auto-reindex failed: {e}")
    yield


app = FastAPI(title="FinBase AI Customer Support Assistant", version="1.0.0", lifespan=lifespan)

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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.PORT, reload=settings.DEBUG)