from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.database import Base, engine
from app.routers import admin, auth, coding, dashboard, interview, resume
from app.services.ai_provider import AIProviderConfigError

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered mock interview platform: adaptive Q&A, resume/JD analysis, "
                "speech & vision analysis, coding challenges, and personalized feedback reports.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(resume.router, prefix=settings.API_V1_PREFIX)
app.include_router(interview.router, prefix=settings.API_V1_PREFIX)
app.include_router(coding.router, prefix=settings.API_V1_PREFIX)
app.include_router(dashboard.router, prefix=settings.API_V1_PREFIX)
app.include_router(admin.router, prefix=settings.API_V1_PREFIX)


@app.exception_handler(AIProviderConfigError)
async def ai_provider_config_error_handler(request: Request, exc: AIProviderConfigError):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.on_event("startup")
def on_startup():
    # For a portfolio/demo deployment, auto-create tables on startup.
    # In a real production rollout, swap this for Alembic migrations (scaffold included).
    Base.metadata.create_all(bind=engine)


@app.get("/api/health", tags=["health"])
def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.ENV}
