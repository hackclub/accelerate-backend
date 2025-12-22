import re
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.project import Project
from app.schemas.ranking import RankingsResponse, SailorStanding, UserRankings

NUM_CHALLENGES = 6
NUM_DISCARDS = 2


def calculate_race_positions(db: Session, challenge_number: int) -> tuple[dict[str, int], int]:
    """
    Calculate positions for a single challenge.
    Returns (positions dict mapping user_id to position, num_scored).
    """
    score_attr = f"challenge{challenge_number}score"
    
    sailors = db.query(User).filter(
        getattr(User, score_attr).isnot(None)
    ).order_by(getattr(User, score_attr).desc()).all()
    
    positions: dict[str, int] = {}
    num_scored = len(sailors)
    
    if num_scored == 0:
        return positions, num_scored
    
    current_position = 1
    previous_score: float | None = None
    
    for i, sailor in enumerate(sailors):
        score = getattr(sailor, score_attr)
        
        if i > 0 and score < previous_score:
            current_position = i + 1
        
        positions[sailor.user_id] = current_position
        previous_score = score
    
    return positions, num_scored


def calculate_series_rankings(db: Session) -> RankingsResponse:
    """
    Calculate series totals and update overall rankings for all sailors.
    """
    all_positions: dict[int, dict[str, int]] = {}
    penalty_scores: dict[int, int] = {}
    
    for challenge_num in range(1, NUM_CHALLENGES + 1):
        positions, num_scored = calculate_race_positions(db, challenge_num)
        all_positions[challenge_num] = positions
        penalty_scores[challenge_num] = num_scored + 1
    
    all_sailors = db.query(User).all()
    
    sailor_data: list[dict] = []
    
    for sailor in all_sailors:
        race_points: list[int] = []
        
        for challenge_num in range(1, NUM_CHALLENGES + 1):
            if sailor.user_id in all_positions[challenge_num]:
                points = all_positions[challenge_num][sailor.user_id]
                race_points.append(points)
            else:
                penalty = penalty_scores[challenge_num]
                race_points.append(penalty)
        
        sorted_points = sorted(race_points, reverse=True)
        num_races_completed = len(race_points)
        actual_discards = min(NUM_DISCARDS, num_races_completed - 1)
        
        discarded = sorted_points[:actual_discards] if actual_discards > 0 else []
        
        total = sum(race_points) - sum(discarded)
        
        sailor_data.append({
            "user_id": sailor.user_id,
            "first_name": sailor.first_name,
            "last_name": sailor.last_name,
            "race_positions": race_points,
            "discarded_positions": discarded,
            "total_points": total,
            "sailor": sailor
        })
    
    sailor_data.sort(key=lambda x: x["total_points"])
    
    current_rank = 1
    previous_total: int | None = None
    standings: list[SailorStanding] = []
    
    for i, data in enumerate(sailor_data):
        total = data["total_points"]
        
        if i > 0 and total > previous_total:
            current_rank = i + 1
        
        data["sailor"].overall_rank = current_rank
        
        standings.append(SailorStanding(
            user_id=data["user_id"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            race_positions=data["race_positions"],
            discarded_positions=data["discarded_positions"],
            total_points=data["total_points"],
            overall_rank=current_rank
        ))
        
        previous_total = total
    
    db.commit()
    
    return RankingsResponse(
        message="Rankings calculated successfully",
        sailors_updated=len(standings),
        standings=standings
    )


def extract_github_username(code_url: str | None) -> str | None:
    if not code_url:
        return None
    match = re.match(r"https?://github\.com/([^/]+)", code_url)
    return match.group(1) if match else None


def get_all_user_rankings(db: Session) -> list[UserRankings]:
    from sqlalchemy import or_
    
    users = db.query(User).filter(
        or_(
            User.challenge1score.isnot(None),
            User.challenge2score.isnot(None),
            User.challenge3score.isnot(None),
            User.challenge4score.isnot(None),
            User.challenge5score.isnot(None),
            User.challenge6score.isnot(None),
        )
    ).order_by(User.overall_rank.asc().nulls_last()).all()
    
    all_positions: dict[int, dict[str, int]] = {}
    for challenge_num in range(1, NUM_CHALLENGES + 1):
        positions, _ = calculate_race_positions(db, challenge_num)
        all_positions[challenge_num] = positions
    
    results: list[UserRankings] = []
    for user in users:
        challenge_ranks = [
            all_positions[cn].get(user.user_id)
            for cn in range(1, NUM_CHALLENGES + 1)
        ]
        project = db.query(Project).filter(Project.user_id == user.user_id, Project.code_url.isnot(None)).first()
        github_username = extract_github_username(project.code_url if project else None)
        results.append(UserRankings(
            github_username=github_username,
            challenge_ranks=challenge_ranks,
            overall_rank=user.overall_rank,
        ))
    return results


def get_user_rankings(db: Session, user_id: str) -> UserRankings:
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    challenge_ranks: list[int | None] = []

    for challenge_num in range(1, NUM_CHALLENGES + 1):
        positions, _ = calculate_race_positions(db, challenge_num)
        challenge_ranks.append(positions.get(user.user_id))

    project = db.query(Project).filter(Project.user_id == user.user_id, Project.code_url.isnot(None)).first()
    github_username = extract_github_username(project.code_url if project else None)

    return UserRankings(
        github_username=github_username,
        challenge_ranks=challenge_ranks,
        overall_rank=user.overall_rank,
    )
