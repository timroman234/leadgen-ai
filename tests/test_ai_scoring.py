"""Tests for AI scoring service (OpenAI calls mocked)."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.ai_scoring import ai_generate_email, ai_score_lead


SAMPLE_LEAD = {
    "email": "maria@acme.com",
    "first_name": "Maria",
    "last_name": "Garcia",
    "phone": "+1-555-0123",
    "company": "Acme Corp",
    "job_title": "VP of Operations",
    "message": "Need a CRM before Q3. Budget approved.",
}

SAMPLE_SCORES = {
    "budget_score": 60,
    "authority_score": 80,
    "need_score": 70,
    "timeline_score": 55,
    "completeness_bonus": 10,
}


def _mock_openai_response(content: str) -> MagicMock:
    """Build a mock OpenAI ChatCompletion response."""
    message = MagicMock()
    message.content = content
    choice = MagicMock()
    choice.message = message
    response = MagicMock()
    response.choices = [choice]
    return response


@pytest.mark.asyncio
async def test_ai_score_lead_success():
    ai_response = json.dumps({
        "ai_adjustment": 10,
        "ai_reasoning": "Strong buying signals detected.",
        "detected_signals": ["budget approved", "Q3 timeline"],
    })

    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=_mock_openai_response(ai_response),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        result = await ai_score_lead(
            lead_data=SAMPLE_LEAD,
            stage1_scores=SAMPLE_SCORES,
            system_prompt="Score this lead.",
            user_prompt="Lead details...",
        )

    assert result["ai_adjustment"] == 10
    assert "Strong buying signals" in result["ai_reasoning"]
    assert len(result["detected_signals"]) == 2


@pytest.mark.asyncio
async def test_ai_score_lead_clamps_positive():
    """Adjustment > 20 should be clamped to 20."""
    ai_response = json.dumps({
        "ai_adjustment": 50,
        "ai_reasoning": "Very strong lead.",
        "detected_signals": [],
    })

    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=_mock_openai_response(ai_response),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        result = await ai_score_lead(
            lead_data=SAMPLE_LEAD,
            stage1_scores=SAMPLE_SCORES,
            system_prompt="Score.",
            user_prompt="Details.",
        )

    assert result["ai_adjustment"] == 20


@pytest.mark.asyncio
async def test_ai_score_lead_clamps_negative():
    """Adjustment < -20 should be clamped to -20."""
    ai_response = json.dumps({
        "ai_adjustment": -35,
        "ai_reasoning": "Spam detected.",
        "detected_signals": [],
    })

    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=_mock_openai_response(ai_response),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        result = await ai_score_lead(
            lead_data=SAMPLE_LEAD,
            stage1_scores=SAMPLE_SCORES,
            system_prompt="Score.",
            user_prompt="Details.",
        )

    assert result["ai_adjustment"] == -20


@pytest.mark.asyncio
async def test_ai_score_lead_invalid_json():
    """Non-JSON response should fallback gracefully."""
    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=_mock_openai_response("This is not JSON"),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        result = await ai_score_lead(
            lead_data=SAMPLE_LEAD,
            stage1_scores=SAMPLE_SCORES,
            system_prompt="Score.",
            user_prompt="Details.",
        )

    assert result["ai_adjustment"] == 0
    assert "Failed to parse" in result["ai_reasoning"]


@pytest.mark.asyncio
async def test_ai_score_lead_api_error():
    """API exception should fallback gracefully."""
    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        side_effect=Exception("Connection timeout"),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        result = await ai_score_lead(
            lead_data=SAMPLE_LEAD,
            stage1_scores=SAMPLE_SCORES,
            system_prompt="Score.",
            user_prompt="Details.",
        )

    assert result["ai_adjustment"] == 0
    assert "unavailable" in result["ai_reasoning"]


@pytest.mark.asyncio
async def test_ai_score_lead_empty_response():
    """Empty content should fallback gracefully."""
    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=_mock_openai_response(None),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        result = await ai_score_lead(
            lead_data=SAMPLE_LEAD,
            stage1_scores=SAMPLE_SCORES,
            system_prompt="Score.",
            user_prompt="Details.",
        )

    assert result["ai_adjustment"] == 0
    assert "empty" in result["ai_reasoning"].lower()


@pytest.mark.asyncio
async def test_ai_score_lead_no_api_key():
    """Missing API key should skip AI scoring."""
    with patch("app.services.ai_scoring.get_settings") as mock_settings:
        mock_settings.return_value.openai_api_key = ""
        result = await ai_score_lead(
            lead_data=SAMPLE_LEAD,
            stage1_scores=SAMPLE_SCORES,
            system_prompt="Score.",
            user_prompt="Details.",
        )

    assert result["ai_adjustment"] == 0
    assert "not configured" in result["ai_reasoning"]


@pytest.mark.asyncio
async def test_ai_score_lead_missing_fields_in_response():
    """Response missing some fields should use defaults."""
    ai_response = json.dumps({
        "ai_adjustment": 5,
    })

    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=_mock_openai_response(ai_response),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        result = await ai_score_lead(
            lead_data=SAMPLE_LEAD,
            stage1_scores=SAMPLE_SCORES,
            system_prompt="Score.",
            user_prompt="Details.",
        )

    assert result["ai_adjustment"] == 5
    assert result["ai_reasoning"] == ""
    assert result["detected_signals"] == []


@pytest.mark.asyncio
async def test_ai_generate_email_success():
    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=_mock_openai_response("Dear Maria, thank you for reaching out."),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        result = await ai_generate_email(
            system_prompt="Write an email.",
            user_prompt="Lead: Maria Garcia.",
        )

    assert "Maria" in result


@pytest.mark.asyncio
async def test_ai_generate_email_failure():
    """API failure should return fallback message."""
    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(
        side_effect=Exception("API error"),
    )

    with patch("app.services.ai_scoring.AsyncOpenAI", return_value=mock_client):
        result = await ai_generate_email(
            system_prompt="Write an email.",
            user_prompt="Lead details.",
        )

    assert "Thank you for reaching out" in result
