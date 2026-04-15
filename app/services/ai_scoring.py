"""OpenAI-powered Stage 2 scoring analysis.

Sends lead data and Stage 1 scores to gpt-4.1-mini for analysis.
Returns an AI adjustment score and reasoning.
"""

import json

import structlog
from openai import AsyncOpenAI

from app.config import get_settings

logger = structlog.get_logger()


async def ai_score_lead(
    lead_data: dict,
    stage1_scores: dict,
    system_prompt: str,
    user_prompt: str,
) -> dict:
    """Call OpenAI to get an AI scoring adjustment.

    Args:
        lead_data: Canonical lead fields.
        stage1_scores: Stage 1 BANT scores dict.
        system_prompt: Rendered system prompt from template.
        user_prompt: Rendered user prompt from template.

    Returns:
        Dict with ai_adjustment (int), ai_reasoning (str),
        detected_signals (list[str]).
    """
    settings = get_settings()

    if not settings.openai_api_key:
        logger.warning("OpenAI API key not configured, skipping AI scoring")
        return _fallback_result("OpenAI API key not configured.")

    client = AsyncOpenAI(api_key=settings.openai_api_key)

    try:
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            max_tokens=settings.openai_max_tokens,
            temperature=settings.openai_temperature,
        )

        content = response.choices[0].message.content
        if not content:
            logger.warning("OpenAI returned empty content")
            return _fallback_result("AI returned empty response.")

        parsed = json.loads(content)

        ai_adjustment = parsed.get("ai_adjustment", 0)
        if not isinstance(ai_adjustment, (int, float)):
            ai_adjustment = 0
        ai_adjustment = max(-20, min(20, int(ai_adjustment)))

        ai_reasoning = parsed.get("ai_reasoning", "")
        if not isinstance(ai_reasoning, str):
            ai_reasoning = str(ai_reasoning)

        detected_signals = parsed.get("detected_signals", [])
        if not isinstance(detected_signals, list):
            detected_signals = []

        return {
            "ai_adjustment": ai_adjustment,
            "ai_reasoning": ai_reasoning,
            "detected_signals": detected_signals,
        }

    except json.JSONDecodeError as e:
        logger.error("Failed to parse OpenAI response as JSON", error=str(e))
        return _fallback_result(f"Failed to parse AI response: {e}")
    except Exception as e:
        logger.error("OpenAI API call failed", error=str(e))
        return _fallback_result(f"AI scoring unavailable: {e}")


async def ai_generate_email(
    system_prompt: str,
    user_prompt: str,
) -> str:
    """Call OpenAI to generate an email body.

    Returns the generated email text, or a fallback message on failure.
    """
    settings = get_settings()

    if not settings.openai_api_key:
        logger.warning("OpenAI API key not configured, skipping email generation")
        return "Thank you for reaching out. A team member will be in touch shortly."

    client = AsyncOpenAI(api_key=settings.openai_api_key)

    try:
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=settings.openai_max_tokens,
            temperature=settings.openai_temperature,
        )

        content = response.choices[0].message.content
        return content or "Thank you for reaching out. A team member will be in touch shortly."

    except Exception as e:
        logger.error("OpenAI email generation failed", error=str(e))
        return "Thank you for reaching out. A team member will be in touch shortly."


def _fallback_result(reason: str) -> dict:
    return {
        "ai_adjustment": 0,
        "ai_reasoning": reason,
        "detected_signals": [],
    }
