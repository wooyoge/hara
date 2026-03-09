"""Training plan routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from hara.db import get_db
from hara.db.repositories import TrainingPlanRepository
from hara.models import TrainingPlan

router = APIRouter(prefix="/plans", tags=["plans"])


@router.get("/{plan_id}", response_model=TrainingPlan)
def get_plan(plan_id: int, db: Session = Depends(get_db)):
    repo = TrainingPlanRepository(db)
    return repo.get(plan_id)
