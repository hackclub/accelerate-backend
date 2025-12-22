from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api.deps import get_db, verify_auth
from app.schemas.ranking import RankingsResponse, UserRankings
from app.crud import rankings as crud

router = APIRouter(
    prefix="/rankings",
    tags=["rankings"],
    dependencies=[Depends(verify_auth)],
)


@router.get("", response_model=List[UserRankings], status_code=status.HTTP_200_OK)
def get_all_rankings(db: Session = Depends(get_db)) -> List[UserRankings]:
    """
    Get all users' rankings sorted by overall rank (ascending).
    """
    return crud.get_all_user_rankings(db)


@router.post("", response_model=RankingsResponse, status_code=status.HTTP_200_OK)
def calculate_rankings(db: Session = Depends(get_db)) -> RankingsResponse:
    """
    Calculate and update overall rankings for all sailors based on their challenge scores.
    
    The algorithm:
    1. For each challenge, ranks sailors by score (higher is better) with tie handling
    2. Sailors who didn't compete in a challenge receive a penalty of (num_scored + 1)
    3. Discards the 2 worst scores for each sailor
    4. Sums remaining scores (lower total is better)
    5. Updates overall_rank in the database
    """
    return crud.calculate_series_rankings(db)


@router.get("/{user_id}", response_model=UserRankings, status_code=status.HTTP_200_OK)
def get_user_rankings(user_id: str, db: Session = Depends(get_db)) -> UserRankings:
    """
    Get a user's rank in each challenge and their overall series rank.
    """
    return crud.get_user_rankings(db, user_id)
