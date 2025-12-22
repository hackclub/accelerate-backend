from pydantic import BaseModel, ConfigDict


class SailorStanding(BaseModel):
    user_id: str
    first_name: str
    last_name: str
    race_positions: list[int]
    discarded_positions: list[int]
    total_points: int
    overall_rank: int


class RankingsResponse(BaseModel):
    message: str
    sailors_updated: int
    standings: list[SailorStanding]
    model_config = ConfigDict(from_attributes=True)


class UserRankings(BaseModel):
    user_id: str
    first_name: str
    last_name: str
    challenge_ranks: list[int | None]
    overall_rank: int | None
    model_config = ConfigDict(from_attributes=True)
