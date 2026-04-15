from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EmailLogResponse(BaseModel):
    id: UUID
    email_type: str
    recipient: str
    subject: str
    provider: str
    status: str
    error_message: str | None = None
    sent_at: datetime

    model_config = ConfigDict(from_attributes=True)
