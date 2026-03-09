"""FastAPI application entry point."""

from fastapi import FastAPI
from hara.api.routes import athletes_router, goals_router, plans_router, workouts_router

app = FastAPI(title="Hara", version="0.1.0")

app.include_router(athletes_router)
app.include_router(goals_router)
app.include_router(plans_router)
app.include_router(workouts_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
