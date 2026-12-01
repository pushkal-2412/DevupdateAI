from pathlib import Path
from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.config import settings
from app.database import init_db, get_db
from app.services.firecrawl_service import firecrawl_service
from app.services.llm_service import llm_service
from app.services.memento_service import memento_service
from app.routes import releases, digest, memory, evaluation

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure tables exist without wiping existing records
    init_db()
    yield

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Developer Release Digest platform collecting verifiable software releases from official sources.",
    lifespan=lifespan
)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static and Template paths
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Include Routers
app.include_router(releases.router)
app.include_router(digest.router)
app.include_router(memory.router)
app.include_router(evaluation.router)

@app.get("/", include_in_schema=False)
def serve_index():
    index_file = TEMPLATES_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "DevUpdate AI backend is running. Template not found."}

@app.get("/api/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except:
        db_ok = False

    return {
        "status": "healthy" if db_ok else "unhealthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database_connected": db_ok,
        "firecrawl_status": "Configured (Live API)" if firecrawl_service.is_configured else "Not Configured",
        "llm_status": llm_service.provider_name,
        "memory_status": memento_service.status if db_ok else "Memory Unavailable"
    }
