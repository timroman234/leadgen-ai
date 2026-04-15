from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class BusinessResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    email_provider: str
    scoring_config: dict
    field_mapping: dict
    timezone: str
    is_active: bool
    crm_webhook_url: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BusinessUpdate(BaseModel):
    name: str | None = None
    email_provider: str | None = None
    email_config: dict | None = None
    scoring_config: dict | None = None
    field_mapping: dict | None = None
    timezone: str | None = None
    crm_webhook_url: str | None = None
