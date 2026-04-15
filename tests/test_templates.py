"""Tests for prompt template CRUD API and rendering."""

import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.prompt_template import PromptTemplate
from tests.conftest import TEST_API_KEY


@pytest_asyncio.fixture
async def sample_template(
    db_session: AsyncSession,
    sample_business,
) -> PromptTemplate:
    template = PromptTemplate(
        business_id=sample_business.id,
        template_type="lead_scoring",
        name="Test Scoring Template",
        system_prompt="You are a scoring assistant for {{ business.name }}.",
        user_prompt="Lead: {{ lead.first_name }} {{ lead.last_name }}",
    )
    db_session.add(template)
    await db_session.flush()
    return template


@pytest.mark.asyncio
async def test_list_templates(
    test_client: AsyncClient,
    sample_template: PromptTemplate,
):
    resp = await test_client.get(
        "/api/v1/templates",
        headers={"X-API-Key": TEST_API_KEY},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["template_type"] == "lead_scoring"
    assert data[0]["name"] == "Test Scoring Template"


@pytest.mark.asyncio
async def test_get_template(
    test_client: AsyncClient,
    sample_template: PromptTemplate,
):
    resp = await test_client.get(
        f"/api/v1/templates/{sample_template.id}",
        headers={"X-API-Key": TEST_API_KEY},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == str(sample_template.id)
    assert data["template_type"] == "lead_scoring"


@pytest.mark.asyncio
async def test_get_template_not_found(test_client: AsyncClient):
    fake_id = uuid.uuid4()
    resp = await test_client.get(
        f"/api/v1/templates/{fake_id}",
        headers={"X-API-Key": TEST_API_KEY},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_create_template(test_client: AsyncClient):
    resp = await test_client.post(
        "/api/v1/templates",
        headers={"X-API-Key": TEST_API_KEY},
        json={
            "template_type": "auto_response_hot",
            "name": "Hot Lead Response",
            "system_prompt": "You are a sales assistant.",
            "user_prompt": "Respond to {{ lead.first_name }}.",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["template_type"] == "auto_response_hot"
    assert data["name"] == "Hot Lead Response"
    assert data["is_active"] is True
    assert data["version"] == 1


@pytest.mark.asyncio
async def test_update_template(
    test_client: AsyncClient,
    sample_template: PromptTemplate,
):
    resp = await test_client.put(
        f"/api/v1/templates/{sample_template.id}",
        headers={"X-API-Key": TEST_API_KEY},
        json={
            "name": "Updated Template Name",
            "system_prompt": "Updated system prompt.",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Updated Template Name"
    assert data["system_prompt"] == "Updated system prompt."
    assert data["version"] == 2  # incremented from 1


@pytest.mark.asyncio
async def test_update_template_deactivate(
    test_client: AsyncClient,
    sample_template: PromptTemplate,
):
    resp = await test_client.put(
        f"/api/v1/templates/{sample_template.id}",
        headers={"X-API-Key": TEST_API_KEY},
        json={"is_active": False},
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False


@pytest.mark.asyncio
async def test_test_render_template(
    test_client: AsyncClient,
    sample_template: PromptTemplate,
    sample_business,
):
    resp = await test_client.post(
        f"/api/v1/templates/{sample_template.id}/test",
        headers={"X-API-Key": TEST_API_KEY},
        json={
            "sample_data": {
                "lead": {
                    "first_name": "Maria",
                    "last_name": "Garcia",
                },
            },
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "Maria" in data["rendered_user_prompt"]
    assert "Garcia" in data["rendered_user_prompt"]
    # Business name should be rendered in system prompt
    assert sample_business.name in data["rendered_system_prompt"]


@pytest.mark.asyncio
async def test_test_render_template_not_found(test_client: AsyncClient):
    fake_id = uuid.uuid4()
    resp = await test_client.post(
        f"/api/v1/templates/{fake_id}/test",
        headers={"X-API-Key": TEST_API_KEY},
        json={"sample_data": {}},
    )
    assert resp.status_code == 404
