# app/main.py
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, Base
from app.api.v1.router import api_router

# Import all models so SQLAlchemy registers them before create_all
from app.models import all_models  # noqa: F401

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup: create all tables ──────────────────────────
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅  DigiCampus API started — all tables ready")
    yield
    # ── Shutdown ─────────────────────────────────────────────
    await engine.dispose()
    print("👋  DigiCampus API shut down")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## DigiCampus API
School management system for Bihar schools.

### Authentication
All endpoints (except `/auth/login`) require a **Bearer token**.
Get your token from `POST /api/v1/auth/login`.

### Roles
- `super_admin` — full access
- `school_admin` — manage their school
- `teacher` — attendance, homework
- `parent` — view own children
- `student` — view own data
    """,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ───────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Global exception handler ───────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error", "error": str(exc)},
    )

# ── Routers ────────────────────────────────────────────────────
app.include_router(api_router, prefix="/api/v1")

# ── Health check ───────────────────────────────────────────────
@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }

@app.get("/", tags=["Health"])
async def root():
    return {
        "message": "Welcome to DigiCampus API",
        "docs": "/docs",
        "version": settings.APP_VERSION,
    }
