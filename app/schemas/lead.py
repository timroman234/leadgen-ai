from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class WebhookResponse(BaseModel):
    status: str
    lead_id: UUID
    message: str


class AssignedToResponse(BaseModel):
    name: str
    email: str

    model_config = ConfigDict(from_attributes=True)


class EmailSentResponse(BaseModel):
    type: str
    sent_at: datetime
    status: str


class LeadSummary(BaseModel):
    id: UUID
    email: str
    first_name: str | None = None
    last_name: str | None = None
    company: str | None = None
    job_title: str | None = None
    status: str
    composite_score: int | None = None
    qualification_result: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LeadDetailResponse(BaseModel):
    id: UUID
    status: str
    email: str
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None
    company: str | None = None
    job_title: str | None = None
    message: str | None = None
    source: str
    custom_fields: dict = {}
    score: "ScoreResponse | None" = None
    assigned_to: AssignedToResponse | None = None
    emails_sent: list[EmailSentResponse] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LeadListResponse(BaseModel):
    items: list[LeadSummary]
    total: int
    page: int
    per_page: int


from app.schemas.score import ScoreResponse

LeadDetailResponse.model_rebuild()
