"""Tests for the lead processing pipeline orchestrator."""

import json
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.business import Business
from app.models.lead import Lead, LeadScore
from app.models.prompt_template import PromptTemplate
from app.pipeline.processor import process_lead


@pytest_asyncio.fixture
async def sample_lead(
    db_session: AsyncSession,
    sample_business: Business,
) -> Lead:
    raw = {
        "firstName": "Maria",
        "lastName": "Garcia",
        "email": "maria@acmecorp.com",
        "phone": "+1-555-0123",
        "company_name": "Acme Corp",
        "title": "VP of Operations",
        "inquiry": (
            "We're looking to implement a new CRM before Q3. "
            "Currently using Salesforce but need something more customizable. "
            "Budget approved for this quarter."
        ),
    }
    lead = Lead(
        id=uuid.uuid4(),
        business_id=sample_business.id,
        email="maria@acmecorp.com",
        first_name="Maria",
        last_name="Garcia",
        phone="+1-555-0123",
        company="Acme Corp",
        job_title="VP of Operations",
        message=(
            "We're looking to implement a new CRM before Q3. "
            "Currently using Salesforce but need something more customizable. "
            "Budget approved for this quarter."
        ),
        raw_payload=raw,
        source="web",
        status="new",
    )
    db_session.add(lead)
    await db_session.flush()
    return lead


@pytest_asyncio.fixture
async def scoring_template(
    db_session: AsyncSession,
    sample_business: Business,
) -> PromptTemplate:
    template = PromptTemplate(
        business_id=sample_business.id,
        template_type="lead_scoring",
        name="Lead Scoring",
        system_prompt="Analyze this lead and provide a JSON response.",
        user_prompt="Lead: {{ lead.first_name }}. Scores: {{ scores.budget_score }}.",
        is_active=True,
    )
    db_session.add(template)
    await db_session.flush()
    return template


def _mock_openai_response(content: str) -> MagicMock:
    message = MagicMock()
    message.content = content
    choice = MagicMock()
    choice.message = message
    response = MagicMock()
    response.choices = [choice]
    return response


@pytest.mark.asyncio
async def test_pipeline_full_flow(
    db_session: AsyncSession,
    sample_business: Business,
    sample_lead: Lead,
    scoring_template: PromptTemplate,
):
    """Full pipeline: Stage 1 + AI scoring + qualification + persist."""
    ai_response = json.dumps({
        "ai_adjustment": 10,
        "ai_reasoning": "Strong buying signals: budget approved, Q3 timeline.",
        "detected_signals": ["budget approved", "Q3 timeline"],
    })

    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=_mock_openai_response(ai_response),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        lead_score = await process_lead(
            db=db_session,
            business=sample_business,
            lead=sample_lead,
        )

    assert lead_score is not None
    assert lead_score.lead_id == sample_lead.id
    assert lead_score.ai_adjustment == 10
    assert "budget approved" in lead_score.ai_reasoning.lower()
    assert lead_score.composite_score >= 0
    assert lead_score.composite_score <= 100
    assert lead_score.qualification_result in ("hot", "warm", "cold", "disqualified")

    # Lead status should be updated
    assert sample_lead.status == "scored"

    # LeadScore should be persisted
    result = await db_session.execute(
        select(LeadScore).where(LeadScore.lead_id == sample_lead.id),
    )
    persisted = result.scalar_one()
    assert persisted.composite_score == lead_score.composite_score


@pytest.mark.asyncio
async def test_pipeline_no_template_fallback(
    db_session: AsyncSession,
    sample_business: Business,
    sample_lead: Lead,
):
    """Pipeline without a scoring template should still work (ai_adjustment=0)."""
    lead_score = await process_lead(
        db=db_session,
        business=sample_business,
        lead=sample_lead,
    )

    assert lead_score is not None
    assert lead_score.ai_adjustment == 0
    assert "No scoring template" in lead_score.ai_reasoning
    assert lead_score.composite_score >= 0
    assert sample_lead.status == "scored"


@pytest.mark.asyncio
async def test_pipeline_ai_failure_fallback(
    db_session: AsyncSession,
    sample_business: Business,
    sample_lead: Lead,
    scoring_template: PromptTemplate,
):
    """Pipeline should succeed even if OpenAI call fails."""
    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        side_effect=Exception("OpenAI is down"),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        lead_score = await process_lead(
            db=db_session,
            business=sample_business,
            lead=sample_lead,
        )

    assert lead_score is not None
    assert lead_score.ai_adjustment == 0
    assert "unavailable" in lead_score.ai_reasoning.lower()
    assert sample_lead.status == "scored"


@pytest.mark.asyncio
async def test_pipeline_scores_persisted_correctly(
    db_session: AsyncSession,
    sample_business: Business,
    sample_lead: Lead,
    scoring_template: PromptTemplate,
):
    """Verify individual BANT scores are persisted."""
    ai_response = json.dumps({
        "ai_adjustment": 0,
        "ai_reasoning": "Average lead.",
        "detected_signals": [],
    })

    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=_mock_openai_response(ai_response),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        lead_score = await process_lead(
            db=db_session,
            business=sample_business,
            lead=sample_lead,
        )

    # All individual scores should be >= 0
    assert lead_score.budget_score >= 0
    assert lead_score.authority_score >= 0
    assert lead_score.need_score >= 0
    assert lead_score.timeline_score >= 0
    assert lead_score.completeness_bonus >= 0

    # Maria Garcia (VP, Acme Corp, budget + Q3 message) should score well
    assert lead_score.authority_score > 0  # VP title
    assert lead_score.budget_score > 0  # budget keywords
    assert lead_score.need_score > 0  # detailed message
    assert lead_score.timeline_score > 0  # Q3 urgency


@pytest.mark.asyncio
async def test_pipeline_negative_ai_adjustment(
    db_session: AsyncSession,
    sample_business: Business,
    sample_lead: Lead,
    scoring_template: PromptTemplate,
):
    """Pipeline with negative AI adjustment should lower composite score."""
    ai_response = json.dumps({
        "ai_adjustment": -15,
        "ai_reasoning": "Competitor inquiry detected.",
        "detected_signals": ["competitor"],
    })

    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=_mock_openai_response(ai_response),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        lead_score = await process_lead(
            db=db_session,
            business=sample_business,
            lead=sample_lead,
        )

    assert lead_score.ai_adjustment == -15
    assert lead_score.composite_score >= 0  # should still be clamped >= 0
