# Routers module
from routers.health import router as health_router
from routers.categories import router as categories_router
from routers.tasks import router as tasks_router
from routers.goals import router as goals_router
from routers.ai import router as ai_router

__all__ = ["health_router", "categories_router", "tasks_router", "goals_router", "ai_router"]
