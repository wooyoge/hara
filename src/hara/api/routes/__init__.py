"""API routes."""

from .athletes import router as athletes_router
from .goals import router as goals_router
from .plans import router as plans_router
from .workouts import router as workouts_router

__all__ = ["athletes_router", "goals_router", "plans_router", "workouts_router"]
