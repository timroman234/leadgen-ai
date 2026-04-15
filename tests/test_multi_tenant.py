"""Multi-tenant isolation tests."""

import hashlib
import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import hash_api_key
from app.models.business import (
    DEFAULT_FIELD_MAPPING,
    DEFAULT_SCORING_CONFIG,
    Business,
)
from app.models.lead import Lead
from app.models.team_member import TeamMember
from app.services.intake import create_lead

from tests.conftest import TEST_API_KEY


SECOND_API_KEY = "stl_test_second_business_key_67890"


@pytest_asyncio.fixture
async def second_business(db_session: AsyncSession) -> Business:
    """Create a second business for isolation testing."""
    business = Business(
        id=uuid.uuid4(),
        name="Second Corp",
        slug="second-corp",
        api_key=SECOND_API_KEY,
        api_key_prefix=SECOND_API_KEY[:12],
        api_key_hash=hashlib.sha256(SECOND_API_KEY.encode()).hexdigest(),
        email_provider="resend",
        email_config={},
        scoring_config=DEFAULT_SCORING_CONFIG.copy(),
        field_mapping=DEFAULT_FIELD_MAPPING.copy(),
        timezone="US/Eastern",
        is_active=True,
    )
    db_session.add(business)
    await db_session.flush()
    return business


@pytest.mark.asyncio
async def test_leads_isolated_between_businesses(
    db_session: AsyncSession,
    sample_business: Business,
    second_business: Business,
):
    """Leads created for one business should not appear under another."""
    lead1 = await create_lead(
        db=db_session,
        business=sample_business,
        raw_payload={"email": "user1@example.com", "firstName": "Alice"},
    )
    lead2 = await create_lead(
        db=db_session,
        business=second_business,
        raw_payload={"email": "user2@example.com", "firstName": "Bob"},
    )
    await db_session.flush()

    # Query leads per business
    result1 = await db_session.execute(
        select(Lead).where(Lead.business_id == sample_business.id),
    )
    result2 = await db_session.execute(
        select(Lead).where(Lead.business_id == second_business.id),
    )

    leads1 = result1.scalars().all()
    leads2 = result2.scalars().all()

    assert len(leads1) == 1
    assert leads1[0].email == "user1@example.com"
    assert len(leads2) == 1
    assert leads2[0].email == "user2@example.com"


@pytest.mark.asyncio
async def test_api_key_hash_uniqueness(
    sample_business: Business,
    second_business: Business,
):
    """Each business should have a distinct API key hash."""
    assert sample_business.api_key_hash != second_business.api_key_hash
    assert sample_business.api_key_prefix != second_business.api_key_prefix


@pytest.mark.asyncio
async def test_hash_api_key_matches_stored(sample_business: Business):
    """hash_api_key() on the raw key should match the stored hash."""
    computed = hash_api_key(TEST_API_KEY)
    assert computed == sample_business.api_key_hash


@pytest.mark.asyncio
async def test_team_members_isolated(
    db_session: AsyncSession,
    sample_business: Business,
    second_business: Business,
):
    """Team members belong to their own business only."""
    db_session.add(TeamMember(
        business_id=sample_business.id,
        name="Alice",
        email="alice@test.com",
        role="closer",
    ))
    db_session.add(TeamMember(
        business_id=second_business.id,
        name="Bob",
        email="bob@test.com",
        role="sdr",
    ))
    await db_session.flush()

    result1 = await db_session.execute(
        select(TeamMember).where(TeamMember.business_id == sample_business.id),
    )
    result2 = await db_session.execute(
        select(TeamMember).where(TeamMember.business_id == second_business.id),
    )

    members1 = result1.scalars().all()
    members2 = result2.scalars().all()

    assert len(members1) == 1
    assert members1[0].name == "Alice"
    assert len(members2) == 1
    assert members2[0].name == "Bob"


@pytest.mark.asyncio
async def test_business_configs_independent(
    sample_business: Business,
    second_business: Business,
):
    """Modifying one business config should not affect another."""
    sample_business.timezone = "US/Pacific"
    assert second_business.timezone == "US/Eastern"
    assert sample_business.name != second_business.name
