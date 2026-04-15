import hashlib
import uuid
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.api.deps import get_current_business, get_db
from app.main import app
from app.models import Base
from app.models.business import (
    DEFAULT_FIELD_MAPPING,
    DEFAULT_SCORING_CONFIG,
    Business,
)
from app.models.team_member import TeamMember

TEST_API_KEY = "stl_test_unit_test_key_12345"

test_engine = create_async_engine(
    "sqlite+aiosqlite:///:memory:",
    echo=False,
)
test_session_maker = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with test_session_maker() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def sample_business(db_session: AsyncSession) -> Business:
    business = Business(
        id=uuid.uuid4(),
        name="Test Corp",
        slug="test-corp",
        api_key=TEST_API_KEY,
        api_key_prefix=TEST_API_KEY[:12],
        api_key_hash=hashlib.sha256(TEST_API_KEY.encode()).hexdigest(),
        email_provider="resend",
        email_config={},
        scoring_config=DEFAULT_SCORING_CONFIG.copy(),
        field_mapping=DEFAULT_FIELD_MAPPING.copy(),
        timezone="UTC",
        is_active=True,
    )
    db_session.add(business)
    await db_session.flush()
    return business


@pytest_asyncio.fixture
async def sample_team_members(
    db_session: AsyncSession,
    sample_business: Business,
) -> list[TeamMember]:
    members = [
        TeamMember(
            business_id=sample_business.id,
            name="Closer One",
            email="closer@test.com",
            role="closer",
            score_threshold_min=75,
            score_threshold_max=100,
        ),
        TeamMember(
            business_id=sample_business.id,
            name="SDR One",
            email="sdr@test.com",
            role="sdr",
            score_threshold_min=45,
            score_threshold_max=74,
        ),
    ]
    for m in members:
        db_session.add(m)
    await db_session.flush()
    return members


@pytest_asyncio.fixture
async def test_client(
    db_session: AsyncSession,
    sample_business: Business,
) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db_session

    async def override_get_business():
        return sample_business

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_business] = override_get_business

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


SAMPLE_LEAD_PAYLOAD = {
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
    "source_page": "https://example.com/contact",
}
