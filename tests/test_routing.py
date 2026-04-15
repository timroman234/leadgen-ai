"""Tests for the lead routing engine."""

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.business import Business
from app.models.lead import Lead
from app.models.team_member import TeamMember
from app.services.routing import reset_round_robin, route_lead


@pytest_asyncio.fixture
async def routable_lead(
    db_session: AsyncSession,
    sample_business: Business,
) -> Lead:
    lead = Lead(
        id=uuid.uuid4(),
        business_id=sample_business.id,
        email="test@example.com",
        first_name="Test",
        last_name="Lead",
        raw_payload={"email": "test@example.com"},
        status="scored",
    )
    db_session.add(lead)
    await db_session.flush()
    return lead


@pytest.fixture(autouse=True)
def _reset_rr():
    """Reset round-robin state before each test."""
    reset_round_robin()
    yield
    reset_round_robin()


@pytest.mark.asyncio
async def test_round_robin_assigns_in_order(
    db_session: AsyncSession,
    sample_business: Business,
    sample_team_members: list[TeamMember],
    routable_lead: Lead,
):
    member = await route_lead(
        db=db_session,
        business=sample_business,
        lead=routable_lead,
        composite_score=50,
    )
    assert member is not None
    assert member.id == sample_team_members[0].id
    assert routable_lead.assigned_to == member.id


@pytest.mark.asyncio
async def test_round_robin_rotates(
    db_session: AsyncSession,
    sample_business: Business,
    sample_team_members: list[TeamMember],
):
    """Two consecutive leads should be assigned to different members."""
    lead1 = Lead(
        id=uuid.uuid4(),
        business_id=sample_business.id,
        email="lead1@test.com",
        raw_payload={"email": "lead1@test.com"},
        status="scored",
    )
    lead2 = Lead(
        id=uuid.uuid4(),
        business_id=sample_business.id,
        email="lead2@test.com",
        raw_payload={"email": "lead2@test.com"},
        status="scored",
    )
    db_session.add_all([lead1, lead2])
    await db_session.flush()

    m1 = await route_lead(db=db_session, business=sample_business, lead=lead1, composite_score=50)
    m2 = await route_lead(db=db_session, business=sample_business, lead=lead2, composite_score=50)

    assert m1 is not None
    assert m2 is not None
    assert m1.id != m2.id


@pytest.mark.asyncio
async def test_round_robin_wraps_around(
    db_session: AsyncSession,
    sample_business: Business,
    sample_team_members: list[TeamMember],
):
    """After assigning to all members, should wrap around to first."""
    leads = []
    for i in range(3):
        lead = Lead(
            id=uuid.uuid4(),
            business_id=sample_business.id,
            email=f"lead{i}@test.com",
            raw_payload={"email": f"lead{i}@test.com"},
            status="scored",
        )
        leads.append(lead)
    db_session.add_all(leads)
    await db_session.flush()

    members_assigned = []
    for lead in leads:
        m = await route_lead(db=db_session, business=sample_business, lead=lead, composite_score=50)
        members_assigned.append(m)

    # Third assignment should wrap back to first member
    assert members_assigned[0].id == members_assigned[2].id


@pytest.mark.asyncio
async def test_threshold_routing(
    db_session: AsyncSession,
    sample_business: Business,
    sample_team_members: list[TeamMember],
    routable_lead: Lead,
):
    """Threshold routing picks member by score range."""
    # Set business to threshold strategy
    config = sample_business.scoring_config.copy()
    config["routing_strategy"] = "threshold"
    sample_business.scoring_config = config
    await db_session.flush()

    # Score 80 should match closer (min=75, max=100)
    member = await route_lead(
        db=db_session,
        business=sample_business,
        lead=routable_lead,
        composite_score=80,
    )
    assert member is not None
    assert member.role == "closer"


@pytest.mark.asyncio
async def test_threshold_routing_sdr_range(
    db_session: AsyncSession,
    sample_business: Business,
    sample_team_members: list[TeamMember],
    routable_lead: Lead,
):
    """Score in SDR range should route to SDR."""
    config = sample_business.scoring_config.copy()
    config["routing_strategy"] = "threshold"
    sample_business.scoring_config = config
    await db_session.flush()

    # Score 50 should match SDR (min=45, max=74)
    member = await route_lead(
        db=db_session,
        business=sample_business,
        lead=routable_lead,
        composite_score=50,
    )
    assert member is not None
    assert member.role == "sdr"


@pytest.mark.asyncio
async def test_no_team_members_returns_none(
    db_session: AsyncSession,
    sample_business: Business,
    routable_lead: Lead,
):
    """No active team members should return None."""
    member = await route_lead(
        db=db_session,
        business=sample_business,
        lead=routable_lead,
        composite_score=50,
    )
    assert member is None


@pytest.mark.asyncio
async def test_threshold_no_match_returns_none(
    db_session: AsyncSession,
    sample_business: Business,
    sample_team_members: list[TeamMember],
    routable_lead: Lead,
):
    """Score outside all ranges returns None."""
    config = sample_business.scoring_config.copy()
    config["routing_strategy"] = "threshold"
    sample_business.scoring_config = config
    await db_session.flush()

    # Score 10 — closer needs 75+, SDR needs 45+
    member = await route_lead(
        db=db_session,
        business=sample_business,
        lead=routable_lead,
        composite_score=10,
    )
    assert member is None
