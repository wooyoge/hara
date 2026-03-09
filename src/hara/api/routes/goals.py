"""Goal routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from hara.db import get_db
from hara.db.repositories import GoalRepository
from hara.models import Goal

router = APIRouter(prefix="/goals", tags=["goals"])


@router.post("/", response_model=Goal)
def create_goal(goal: Goal, db: Session = Depends(get_db)):
    repo = GoalRepository(db)
    return repo.create(goal)


@router.get("/{goal_id}", response_model=Goal)
def get_goal(goal_id: int, db: Session = Depends(get_db)):
    repo = GoalRepository(db)
    return repo.get(goal_id)
