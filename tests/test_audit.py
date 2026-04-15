"""Tests for the audit logging service."""

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.business import Business
from app.services.audit import log_event


@pytest.mark.asyncio
async def test_log_event_basic(
    db_session: AsyncSession,
    sample_business: Business,
):
    entry = await log_event(
        db=db_session,
        business_id=sample_business.id,
        event_type="lead_created",
        event_data={"email": "test@example.com"},
    )

    assert entry.event_type == "lead_created"
    assert entry.business_id == sample_business.id
    assert entry.lead_id is None
    assert entry.event_data["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_log_event_with_lead_id(
    db_session: AsyncSession,
    sample_business: Business,
):
    lead_id = uuid.uuid4()
    entry = await log_event(
        db=db_session,
        business_id=sample_business.id,
        event_type="lead_scored",
        event_data={"composite_score": 85},
        lead_id=lead_id,
    )

    assert entry.lead_id == lead_id
    assert entry.event_data["composite_score"] == 85


@pytest.mark.asyncio
async def test_log_event_persisted(
    db_session: AsyncSession,
    sample_business: Business,
):
    await log_event(
        db=db_session,
        business_id=sample_business.id,
        event_type="config_updated",
        event_data={"field": "scoring_config"},
    )

    result = await db_session.execute(
        select(AuditLog).where(
            AuditLog.business_id == sample_business.id,
            AuditLog.event_type == "config_updated",
        ),
    )
    entries = result.scalars().all()
    assert len(entries) == 1
    assert entries[0].event_data["field"] == "scoring_config"


@pytest.mark.asyncio
async def test_multiple_events(
    db_session: AsyncSession,
    sample_business: Business,
):
    for event_type in ["lead_created", "lead_scored", "lead_routed", "email_sent"]:
        await log_event(
            db=db_session,
            business_id=sample_business.id,
            event_type=event_type,
            event_data={"step": event_type},
        )

    result = await db_session.execute(
        select(AuditLog).where(AuditLog.business_id == sample_business.id),
    )
    entries = result.scalars().all()
    assert len(entries) == 4
