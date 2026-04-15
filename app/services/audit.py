"""Audit logging service.

Records all significant events for compliance and debugging.
"""

import uuid

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog

logger = structlog.get_logger()


async def log_event(
    db: AsyncSession,
    business_id: uuid.UUID,
    event_type: str,
    event_data: dict,
    lead_id: uuid.UUID | None = None,
) -> AuditLog:
    """Create an audit log entry.

    Event types:
        - lead_created
        - lead_scored
        - lead_routed
        - email_sent
        - email_failed
        - config_updated
        - template_updated
    """
    entry = AuditLog(
        business_id=business_id,
        lead_id=lead_id,
        event_type=event_type,
        event_data=event_data,
    )
    db.add(entry)
    await db.flush()

    logger.info(
        "Audit event logged",
        event_type=event_type,
        business_id=str(business_id),
        lead_id=str(lead_id) if lead_id else None,
    )

    return entry
