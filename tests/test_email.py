"""Tests for email service (provider mocked)."""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.business import Business
from app.models.email_log import EmailLog
from app.models.lead import Lead, LeadScore
from app.models.prompt_template import PromptTemplate
from app.models.team_member import TeamMember
from app.providers.base import EmailResult
from app.services.email_service import (
    _wrap_html_email,
    send_auto_response,
    send_team_notification,
)


@pytest_asyncio.fixture
async def email_lead(
    db_session: AsyncSession,
    sample_business: Business,
) -> Lead:
    lead = Lead(
        id=uuid.uuid4(),
        business_id=sample_business.id,
        email="maria@acme.com",
        first_name="Maria",
        last_name="Garcia",
        company="Acme Corp",
        job_title="VP of Operations",
        message="Need CRM before Q3.",
        raw_payload={"email": "maria@acme.com"},
        status="scored",
    )
    db_session.add(lead)
    await db_session.flush()
    return lead


@pytest_asyncio.fixture
async def lead_score(
    db_session: AsyncSession,
    email_lead: Lead,
) -> LeadScore:
    score = LeadScore(
        lead_id=email_lead.id,
        composite_score=80,
        budget_score=60,
        authority_score=80,
        need_score=70,
        timeline_score=55,
        completeness_bonus=10,
        ai_adjustment=5,
        ai_reasoning="Strong buying signals.",
        qualification_result="hot",
    )
    db_session.add(score)
    await db_session.flush()
    return score


@pytest_asyncio.fixture
async def auto_response_template(
    db_session: AsyncSession,
    sample_business: Business,
) -> PromptTemplate:
    template = PromptTemplate(
        business_id=sample_business.id,
        template_type="auto_response_hot",
        name="Hot Lead Response",
        system_prompt="Write a response for {{ business.name }}.",
        user_prompt="Lead: {{ lead.first_name }}",
        is_active=True,
    )
    db_session.add(template)
    await db_session.flush()
    return template


@pytest_asyncio.fixture
async def notification_template(
    db_session: AsyncSession,
    sample_business: Business,
) -> PromptTemplate:
    template = PromptTemplate(
        business_id=sample_business.id,
        template_type="team_notification",
        name="Team Notification",
        system_prompt="Summarize this lead.",
        user_prompt="New {{ score.qualification_result }} lead: {{ lead.first_name }}",
        is_active=True,
    )
    db_session.add(template)
    await db_session.flush()
    return template


def _mock_provider(success: bool = True):
    """Return a mock email provider."""
    provider = MagicMock()
    provider.provider_name = "mock"
    provider.send_email = AsyncMock(
        return_value=EmailResult(
            success=success,
            provider="mock",
            message_id="msg_123" if success else None,
            error=None if success else "Send failed",
        ),
    )
    return provider


@pytest.mark.asyncio
async def test_send_auto_response_success(
    db_session: AsyncSession,
    sample_business: Business,
    email_lead: Lead,
    lead_score: LeadScore,
    auto_response_template: PromptTemplate,
):
    mock_prov = _mock_provider(success=True)

    with (
        patch("app.services.email_service.get_email_provider", return_value=mock_prov),
        patch("app.services.email_service.ai_generate_email", new_callable=AsyncMock, return_value="Dear Maria, thanks for reaching out!"),
    ):
        result = await send_auto_response(
            db=db_session,
            business=sample_business,
            lead=email_lead,
            score=lead_score,
        )

    assert result is not None
    assert result.success is True
    mock_prov.send_email.assert_called_once()

    # Check email log was created
    logs = await db_session.execute(
        select(EmailLog).where(EmailLog.lead_id == email_lead.id),
    )
    log = logs.scalar_one()
    assert log.email_type == "auto_response"
    assert log.status == "sent"


@pytest.mark.asyncio
async def test_send_auto_response_no_template(
    db_session: AsyncSession,
    sample_business: Business,
    email_lead: Lead,
    lead_score: LeadScore,
):
    """No template -> returns None, no email sent."""
    result = await send_auto_response(
        db=db_session,
        business=sample_business,
        lead=email_lead,
        score=lead_score,
    )
    assert result is None


@pytest.mark.asyncio
async def test_send_auto_response_disqualified(
    db_session: AsyncSession,
    sample_business: Business,
    email_lead: Lead,
    lead_score: LeadScore,
):
    """Disqualified tier -> returns None."""
    lead_score.qualification_result = "disqualified"
    await db_session.flush()

    result = await send_auto_response(
        db=db_session,
        business=sample_business,
        lead=email_lead,
        score=lead_score,
    )
    assert result is None


@pytest.mark.asyncio
async def test_send_auto_response_failure_logged(
    db_session: AsyncSession,
    sample_business: Business,
    email_lead: Lead,
    lead_score: LeadScore,
    auto_response_template: PromptTemplate,
):
    mock_prov = _mock_provider(success=False)

    with (
        patch("app.services.email_service.get_email_provider", return_value=mock_prov),
        patch("app.services.email_service.ai_generate_email", new_callable=AsyncMock, return_value="Hello"),
    ):
        result = await send_auto_response(
            db=db_session,
            business=sample_business,
            lead=email_lead,
            score=lead_score,
        )

    assert result is not None
    assert result.success is False

    logs = await db_session.execute(
        select(EmailLog).where(EmailLog.lead_id == email_lead.id),
    )
    log = logs.scalar_one()
    assert log.status == "failed"
    assert log.error_message == "Send failed"


@pytest.mark.asyncio
async def test_send_team_notification(
    db_session: AsyncSession,
    sample_business: Business,
    email_lead: Lead,
    lead_score: LeadScore,
    sample_team_members: list[TeamMember],
    notification_template: PromptTemplate,
):
    mock_prov = _mock_provider(success=True)
    member = sample_team_members[0]

    with (
        patch("app.services.email_service.get_email_provider", return_value=mock_prov),
        patch("app.services.email_service.ai_generate_email", new_callable=AsyncMock, return_value="New hot lead assigned to you."),
    ):
        result = await send_team_notification(
            db=db_session,
            business=sample_business,
            lead=email_lead,
            score=lead_score,
            team_member=member,
        )

    assert result is not None
    assert result.success is True

    # Should have been sent to team member's email
    call_kwargs = mock_prov.send_email.call_args
    assert call_kwargs[1]["to"] == member.email or call_kwargs.args[0] == member.email


def test_wrap_html_email():
    body = "Hello World\nSecond line"
    html = _wrap_html_email(body, "Test Corp")
    assert "Test Corp" in html
    assert "Hello World" in html
    assert "<br>" in html
    assert "<!DOCTYPE html>" in html
