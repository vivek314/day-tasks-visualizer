"""
Day Tasks Visualizer API
========================
A FastAPI backend for tracking daily tasks with AI-powered features.

Architecture:
- config/     - Configuration (database, settings, logging)
- models/     - Pydantic schemas
- repositories/ - Data access layer
- services/   - Business logic layer
- routers/    - API endpoints (controllers)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.logging import logger
from config.database import init_database
from config.settings import settings
from routers import health_router, categories_router, tasks_router, goals_router, ai_router

# Create FastAPI app
app = FastAPI(
    title="Day Tasks Visualizer API",
    version="2.0.0",
    description="Task tracking with AI-powered categorization and productivity coaching"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router)
app.include_router(categories_router)
app.include_router(tasks_router)
app.include_router(goals_router)
app.include_router(ai_router)


@app.on_event("startup")
def startup():
    """Initialize application on startup."""
    logger.info("=" * 60)
    logger.info("🚀 STARTING Day Tasks Visualizer API (Python/FastAPI)")
    logger.info("=" * 60)
    
    # Check GROQ_API_KEY on startup
    if settings.GROQ_API_KEY:
        logger.info(f"✅ GROQ_API_KEY is set (length: {len(settings.GROQ_API_KEY)})")
    else:
        logger.warning("⚠️ GROQ_API_KEY is NOT set - AI features will not work!")
    
    init_database()
    logger.info("✅ Database initialized")
    logger.info("🚀 Server ready to accept requests!")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3000)
