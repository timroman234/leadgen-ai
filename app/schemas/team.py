"""Pydantic schemas for team member endpoints."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr


class TeamMemberResponse(BaseModel):
    id: UUID
    name: str
    email: str
    role: str
    score_threshold_min: int
    score_threshold_max: int
    is_active: bool
    notification_channels: list
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TeamMemberCreate(BaseModel):
    name: str
    email: EmailStr
    role: str = "sdr"
    score_threshold_min: int = 0
    score_threshold_max: int = 100
    notification_channels: list = ["email"]


class TeamMemberUpdate(BaseModel):
    name: str | None = None
    email: EmailStr | None = None
    role: str | None = None
    score_threshold_min: int | None = None
    score_threshold_max: int | None = None
    is_active: bool | None = None
    notification_channels: list | None = None
