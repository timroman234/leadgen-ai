"""Integration tests — full pipeline, CSV export, rate limiting, encryption."""

import hashlib
import json
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_business, get_db
from app.main import app
from app.models.business import Business
from app.models.lead import Lead, LeadScore
from app.models.team_member import TeamMember
from app.services.encryption import decrypt_dict, encrypt_dict, generate_encryption_key
from app.services.scoring import score_lead
from app.services.qualification import qualify_lead

from tests.conftest import SAMPLE_LEAD_PAYLOAD, TEST_API_KEY


# ---- Encryption tests ----

def test_generate_encryption_key():
    """Generated key should be a valid Fernet key string."""
    key = generate_encryption_key()
    assert isinstance(key, str)
    assert len(key) > 20


def test_encrypt_decrypt_roundtrip():
    """Encrypting then decrypting should return the original dict."""
    key = generate_encryption_key()
    data = {"api_key": "sk_test_123", "host": "smtp.example.com"}

    with patch("app.services.encryption.get_settings") as mock_settings:
        mock_settings.return_value.encryption_key = key
        encrypted = encrypt_dict(data)
        assert encrypted != json.dumps(data)  # Should be different (encrypted)

        decrypted = decrypt_dict(encrypted)
        assert decrypted == data


def test_decrypt_plain_json_fallback():
    """When no encryption key is set, decrypt should handle plain JSON."""
    plain_json = json.dumps({"host": "smtp.example.com"})

    with patch("app.services.encryption.get_settings") as mock_settings:
        mock_settings.return_value.encryption_key = ""
        result = decrypt_dict(plain_json)
        assert result == {"host": "smtp.example.com"}


def test_encrypt_no_key_returns_plain_json():
    """Without encryption key, encrypt_dict returns plain JSON."""
    data = {"foo": "bar"}

    with patch("app.services.encryption.get_settings") as mock_settings:
        mock_settings.return_value.encryption_key = ""
        result = encrypt_dict(data)
        assert json.loads(result) == data


# ---- CSV export tests ----

@pytest.mark.asyncio
async def test_csv_export_empty(
    db_session: AsyncSession,
    sample_business: Business,
):
    """CSV export with no leads should return headers only."""
    async def override_get_db():
        yield db_session

    async def override_get_business():
        return sample_business

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_business] = override_get_business

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/api/v1/leads/export",
            headers={"X-API-Key": TEST_API_KEY},
        )

    app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert "text/csv" in resp.headers["content-type"]
    lines = resp.text.strip().split("\n")
    assert len(lines) == 1  # Header only
    assert "email" in lines[0]
    assert "composite_score" in lines[0]


@pytest.mark.asyncio
async def test_csv_export_with_lead(
    db_session: AsyncSession,
    sample_business: Business,
):
    """CSV export should include lead data."""
    from app.services.intake import create_lead

    lead = await create_lead(
        db=db_session,
        business=sample_business,
        raw_payload={"email": "csv@test.com", "firstName": "CSV"},
    )
    await db_session.flush()

    async def override_get_db():
        yield db_session

    async def override_get_business():
        return sample_business

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_business] = override_get_business

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/api/v1/leads/export",
            headers={"X-API-Key": TEST_API_KEY},
        )

    app.dependency_overrides.clear()

    assert resp.status_code == 200
    lines = resp.text.strip().split("\n")
    assert len(lines) == 2  # Header + 1 data row
    assert "csv@test.com" in lines[1]


# ---- Scoring + qualification integration ----

@pytest.mark.asyncio
async def test_full_scoring_and_qualification_flow(sample_business: Business):
    """End-to-end: raw payload → score → qualify with correct tier."""
    lead_data = {
        "email": "maria@acmecorp.com",
        "first_name": "Maria",
        "last_name": "Garcia",
        "phone": "+1-555-0123",
        "company": "Acme Corp",
        "job_title": "VP of Operations",
        "message": (
            "We're looking to implement a new CRM before Q3. "
            "Currently using Salesforce but need something more customizable. "
            "Budget approved for this quarter."
        ),
    }

    scores = score_lead(lead_data, sample_business.scoring_config)

    # VP title → high authority, budget mentions → high budget, etc.
    assert scores["authority_score"] > 0
    assert scores["budget_score"] > 0
    assert scores["need_score"] > 0
    assert scores["timeline_score"] > 0

    composite, tier = qualify_lead(scores, sample_business.scoring_config, ai_adjustment=0)
    assert 0 <= composite <= 100
    assert tier in ("hot", "warm", "cold", "disqualified")


# ---- CRM webhook test ----

@pytest.mark.asyncio
async def test_crm_webhook_sends_on_configured_url():
    """CRM webhook should POST to the configured URL."""
    from app.services.crm_webhook import send_crm_webhook
    from unittest.mock import MagicMock
    import uuid

    business = MagicMock(spec=Business)
    business.crm_webhook_url = "https://crm.example.com/webhook"
    business.id = uuid.uuid4()
    business.name = "Test"
    business.slug = "test"

    lead = MagicMock(spec=Lead)
    lead.id = uuid.uuid4()
    lead.email = "test@example.com"
    lead.first_name = "Test"
    lead.last_name = "User"
    lead.phone = None
    lead.company = "Test Co"
    lead.job_title = "Dev"
    lead.message = "Hello"
    lead.source_url = None
    lead.status = "scored"

    score = MagicMock(spec=LeadScore)
    score.composite_score = 80
    score.qualification_result = "hot"
    score.budget_score = 60
    score.authority_score = 70
    score.need_score = 65
    score.timeline_score = 50
    score.ai_adjustment = 5
    score.ai_reasoning = "Strong signals"

    mock_response = AsyncMock()
    mock_response.status_code = 200
    mock_response.raise_for_status = lambda: None

    with patch("app.services.crm_webhook.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_cls.return_value = mock_client

        result = await send_crm_webhook(business, lead, score)

    assert result is True
    mock_client.post.assert_called_once()
    call_args = mock_client.post.call_args
    assert call_args[0][0] == "https://crm.example.com/webhook"


@pytest.mark.asyncio
async def test_crm_webhook_skipped_when_no_url():
    """CRM webhook should return False when no URL configured."""
    from app.services.crm_webhook import send_crm_webhook
    from unittest.mock import MagicMock

    business = MagicMock(spec=Business)
    business.crm_webhook_url = None

    result = await send_crm_webhook(business, MagicMock(), MagicMock())
    assert result is False


# ---- Rate limit header test ----

@pytest.mark.asyncio
async def test_rate_limit_headers_present(
    db_session: AsyncSession,
    sample_business: Business,
):
    """Responses should include X-RateLimit-* headers."""
    async def override_get_db():
        yield db_session

    async def override_get_business():
        return sample_business

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_business] = override_get_business

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/api/v1/health",
            headers={"X-API-Key": TEST_API_KEY},
        )

    app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert "x-ratelimit-limit" in resp.headers
    assert "x-ratelimit-remaining" in resp.headers
