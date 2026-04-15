from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TemplateResponse(BaseModel):
    id: UUID
    template_type: str
    name: str
    system_prompt: str
    user_prompt: str
    is_active: bool
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TemplateCreate(BaseModel):
    template_type: str
    name: str
    system_prompt: str
    user_prompt: str


class TemplateUpdate(BaseModel):
    name: str | None = None
    system_prompt: str | None = None
    user_prompt: str | None = None
    is_active: bool | None = None


class TemplateTestRequest(BaseModel):
    sample_data: dict = {}


class TemplateTestResponse(BaseModel):
    rendered_system_prompt: str
    rendered_user_prompt: str
