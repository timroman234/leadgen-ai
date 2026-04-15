from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ScoreResponse(BaseModel):
    composite_score: int
    qualification_result: str
    budget_score: int
    authority_score: int
    need_score: int
    timeline_score: int
    completeness_bonus: int
    ai_adjustment: int
    ai_reasoning: str | None = None
    scored_at: datetime

    model_config = {"from_attributes": True}
