"""Seed default data for a business."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.business import (
    DEFAULT_FIELD_MAPPING,
    DEFAULT_SCORING_CONFIG,
    Business,
)
from app.models.prompt_template import PromptTemplate
from app.models.team_member import TeamMember
from scripts.generate_api_key import generate_api_key, get_key_prefix, hash_api_key


DEFAULT_PROMPT_TEMPLATES = [
    {
        "template_type": "lead_scoring",
        "name": "Lead Scoring Analysis",
        "system_prompt": (
            "You are a lead scoring assistant. Analyze the following lead data "
            "and the preliminary BANT scores. Provide a JSON response with:\n"
            '- "ai_adjustment": integer from -20 to +20 adjusting the composite score\n'
            '- "ai_reasoning": string explaining your adjustment\n'
            '- "detected_signals": list of strings describing additional buying '
            "signals found in the free text\n\n"
            "Consider: buying intent, urgency, decision-making authority, budget "
            "signals, specificity of needs, and any red flags (spam, competitors, "
            "students, etc)."
        ),
        "user_prompt": (
            "Lead details:\n"
            "Name: {{ lead.first_name }} {{ lead.last_name }}\n"
            "Email: {{ lead.email }}\n"
            "Company: {{ lead.company }}\n"
            "Title: {{ lead.job_title }}\n"
            "Phone: {{ lead.phone }}\n"
            "Message: {{ lead.message }}\n\n"
            "Preliminary BANT Scores:\n"
            "  Budget: {{ scores.budget_score }}\n"
            "  Authority: {{ scores.authority_score }}\n"
            "  Need: {{ scores.need_score }}\n"
            "  Timeline: {{ scores.timeline_score }}\n"
            "  Completeness: {{ scores.completeness_bonus }}\n\n"
            "Provide your JSON adjustment."
        ),
    },
    {
        "template_type": "auto_response_hot",
        "name": "Auto-Response (Hot Lead)",
        "system_prompt": (
            "You are a professional sales assistant for {{ business.name }}. "
            "Write a warm, enthusiastic email response to a high-value inbound lead. "
            "The tone should be professional but personable. Include a specific "
            "call-to-action to schedule a call or meeting. Reference specific details "
            "from their inquiry to show you've read and understood their needs. "
            "Keep the email under 200 words. Do not use overly salesy language."
        ),
        "user_prompt": (
            "Lead details:\n"
            "Name: {{ lead.first_name }} {{ lead.last_name }}\n"
            "Company: {{ lead.company }}\n"
            "Title: {{ lead.job_title }}\n"
            "Their message: {{ lead.message }}"
        ),
    },
    {
        "template_type": "auto_response_warm",
        "name": "Auto-Response (Warm Lead)",
        "system_prompt": (
            "You are a professional sales assistant for {{ business.name }}. "
            "Write a helpful email response to an inbound lead who has shown moderate "
            "interest. The tone should be informative and supportive. Offer a helpful "
            "resource or next step without being pushy. Ask one thoughtful question "
            "to learn more about their needs. Keep the email under 150 words."
        ),
        "user_prompt": (
            "Lead details:\n"
            "Name: {{ lead.first_name }} {{ lead.last_name }}\n"
            "Company: {{ lead.company }}\n"
            "Title: {{ lead.job_title }}\n"
            "Their message: {{ lead.message }}"
        ),
    },
    {
        "template_type": "auto_response_cold",
        "name": "Auto-Response (Cold Lead)",
        "system_prompt": (
            "You are a professional sales assistant for {{ business.name }}. "
            "Write a brief, friendly acknowledgment email. Thank them for reaching "
            "out, provide one piece of useful information or a link to a relevant "
            "resource, and let them know someone will follow up if they have "
            "questions. Keep the email under 100 words. Low-pressure tone."
        ),
        "user_prompt": (
            "Lead details:\n"
            "Name: {{ lead.first_name }} {{ lead.last_name }}\n"
            "Their message: {{ lead.message }}"
        ),
    },
    {
        "template_type": "team_notification",
        "name": "Team Notification",
        "system_prompt": (
            "You are an internal lead routing assistant. Summarize this lead "
            "for the sales team member in a clear, scannable format. Include the "
            "recommended next action based on the lead's qualification tier."
        ),
        "user_prompt": (
            "New {{ score.qualification_result | upper }} lead assigned to you.\n\n"
            "Lead: {{ lead.first_name }} {{ lead.last_name }}\n"
            "Company: {{ lead.company }}\n"
            "Title: {{ lead.job_title }}\n"
            "Email: {{ lead.email }}\n"
            "Phone: {{ lead.phone }}\n\n"
            "Score: {{ score.composite_score }}/100 ({{ score.qualification_result }})\n"
            "  - Budget: {{ score.budget_score }}\n"
            "  - Authority: {{ score.authority_score }}\n"
            "  - Need: {{ score.need_score }}\n"
            "  - Timeline: {{ score.timeline_score }}\n\n"
            "AI Analysis: {{ score.ai_reasoning }}\n\n"
            "Their message: {{ lead.message }}\n\n"
            "Provide a 2-sentence recommended action for this team member."
        ),
    },
]


async def seed_demo_business(db: AsyncSession) -> tuple[Business, str]:
    """Create a demo business with team members.

    Returns (business, api_key_plaintext).
    Skips if demo-corp already exists.
    """
    result = await db.execute(
        select(Business).where(Business.slug == "demo-corp"),
    )
    existing = result.scalar_one_or_none()
    if existing:
        # Ensure prompt templates exist (idempotent)
        tmpl_result = await db.execute(
            select(PromptTemplate).where(
                PromptTemplate.business_id == existing.id,
            ),
        )
        if not tmpl_result.scalars().first():
            await seed_prompt_templates(db, existing.id)
        return existing, existing.api_key

    api_key = generate_api_key("stl_test_")

    business = Business(
        id=uuid.uuid4(),
        name="Demo Corp",
        slug="demo-corp",
        api_key=api_key,
        api_key_prefix=get_key_prefix(api_key),
        api_key_hash=hash_api_key(api_key),
        email_provider="resend",
        email_config={},
        scoring_config=DEFAULT_SCORING_CONFIG.copy(),
        field_mapping=DEFAULT_FIELD_MAPPING.copy(),
        timezone="UTC",
        is_active=True,
    )
    db.add(business)
    await db.flush()

    team_members = [
        TeamMember(
            business_id=business.id,
            name="Carlos Reyes",
            email="carlos@democorp.example.com",
            role="closer",
            score_threshold_min=75,
            score_threshold_max=100,
            is_active=True,
        ),
        TeamMember(
            business_id=business.id,
            name="Sarah Chen",
            email="sarah@democorp.example.com",
            role="sdr",
            score_threshold_min=45,
            score_threshold_max=74,
            is_active=True,
        ),
        TeamMember(
            business_id=business.id,
            name="Alex Rivera",
            email="alex@democorp.example.com",
            role="sdr",
            score_threshold_min=0,
            score_threshold_max=44,
            is_active=True,
        ),
    ]

    for member in team_members:
        db.add(member)

    await db.flush()

    await seed_prompt_templates(db, business.id)

    return business, api_key


async def seed_prompt_templates(
    db: AsyncSession,
    business_id: uuid.UUID,
) -> list[PromptTemplate]:
    """Seed default prompt templates for a business."""
    templates = []
    for tmpl_data in DEFAULT_PROMPT_TEMPLATES:
        template = PromptTemplate(
            business_id=business_id,
            template_type=tmpl_data["template_type"],
            name=tmpl_data["name"],
            system_prompt=tmpl_data["system_prompt"],
            user_prompt=tmpl_data["user_prompt"],
        )
        db.add(template)
        templates.append(template)
    await db.flush()
    return templates
