"""Athlete routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from hara.db import get_db
from hara.db.repositories import AthleteRepository
from hara.models import Athlete

router = APIRouter(prefix="/athletes", tags=["athletes"])


@router.post("/", response_model=Athlete)
def create_athlete(athlete: Athlete, db: Session = Depends(get_db)):
    repo = AthleteRepository(db)
    return repo.create(athlete)


@router.get("/{athlete_id}", response_model=Athlete)
def get_athlete(athlete_id: int, db: Session = Depends(get_db)):
    repo = AthleteRepository(db)
    return repo.get(athlete_id)
