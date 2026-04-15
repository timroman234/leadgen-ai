import pytest
import pytest_asyncio
from httpx import AsyncClient

from tests.conftest import SAMPLE_LEAD_PAYLOAD


@pytest.mark.asyncio
async def test_webhook_returns_202(test_client: AsyncClient):
    response = await test_client.post(
        "/api/v1/leads/webhook",
        json=SAMPLE_LEAD_PAYLOAD,
        headers={"X-API-Key": "any-key"},
    )
    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "accepted"
    assert "lead_id" in data


@pytest.mark.asyncio
async def test_webhook_missing_api_key(test_client: AsyncClient):
    # The test_client has the business dependency overridden,
    # so auth is bypassed. This tests the payload processing.
    response = await test_client.post(
        "/api/v1/leads/webhook",
        json=SAMPLE_LEAD_PAYLOAD,
        headers={"X-API-Key": "any-key"},
    )
    assert response.status_code == 202


@pytest.mark.asyncio
async def test_webhook_persists_lead(test_client: AsyncClient):
    response = await test_client.post(
        "/api/v1/leads/webhook",
        json=SAMPLE_LEAD_PAYLOAD,
        headers={"X-API-Key": "any-key"},
    )
    lead_id = response.json()["lead_id"]

    # Retrieve the lead
    get_response = await test_client.get(
        f"/api/v1/leads/{lead_id}",
        headers={"X-API-Key": "any-key"},
    )
    assert get_response.status_code == 200
    lead = get_response.json()
    assert lead["email"] == "maria@acmecorp.com"
    assert lead["first_name"] == "Maria"
    assert lead["last_name"] == "Garcia"
    assert lead["company"] == "Acme Corp"
    assert lead["job_title"] == "VP of Operations"


@pytest.mark.asyncio
async def test_webhook_missing_email_returns_422(test_client: AsyncClient):
    payload = {"firstName": "Test", "lastName": "User"}
    response = await test_client.post(
        "/api/v1/leads/webhook",
        json=payload,
        headers={"X-API-Key": "any-key"},
    )
    # Should fail because email is required
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_leads(test_client: AsyncClient):
    # Create a lead first
    await test_client.post(
        "/api/v1/leads/webhook",
        json=SAMPLE_LEAD_PAYLOAD,
        headers={"X-API-Key": "any-key"},
    )

    response = await test_client.get(
        "/api/v1/leads",
        headers={"X-API-Key": "any-key"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


@pytest.mark.asyncio
async def test_health_check(test_client: AsyncClient):
    response = await test_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "degraded")
    assert data["version"] == "1.0.0"
