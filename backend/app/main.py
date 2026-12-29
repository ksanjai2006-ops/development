from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import analysis, auth, chat, dashboard, documents, reports
from app.core.config import settings
from app.core.database import close_mongo_connection, connect_to_mongo, db_manager
from app.services.ai_processor import check_ollama_health


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo()
    yield
    await close_mongo_connection()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["Health"])
async def health_check():
    """Verify API, MongoDB, and Ollama runtime connectivity."""
    mongo_ok = False
    try:
        if db_manager.client is not None:
            await db_manager.client.admin.command("ping")
            mongo_ok = True
    except Exception:
        mongo_ok = False

    ollama_info = await check_ollama_health()
    return {
        "status": "ok" if mongo_ok else "degraded",
        "mongodb": "connected" if mongo_ok else "disconnected",
        "ollama": ollama_info,
    }


app.include_router(auth.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(analysis.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(reports.router, prefix="/api")

