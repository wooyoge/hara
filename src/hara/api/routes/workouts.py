"""Workout routes."""

from fastapi import APIRouter

router = APIRouter(prefix="/workouts", tags=["workouts"])


@router.get("/today")
def get_today_workout():
    return {"message": "Today's workout"}
