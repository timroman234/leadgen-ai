"""Lead processing pipeline orchestrator.

Coordinates the full lead processing flow:
  1. Stage 1: Rule-based BANT scoring
  2. Stage 2: AI scoring adjustment
  3. Composite score + qualification decision
  4. Persist LeadScore
  5. Update lead status
  6. Route lead to team member
  7. Send auto-response email
  8. Send team notification
  9. Audit all events
"""

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.business import Business
from app.models.lead import Lead, LeadScore
from app.models.prompt_template import PromptTemplate
from app.services.ai_scoring import ai_score_lead
from app.services.audit import log_event
from app.services.crm_webhook import send_crm_webhook
from app.services.email_service import send_auto_response, send_team_notification
from app.services.qualification import qualify_lead
from app.services.routing import route_lead
from app.services.scoring import score_lead
from app.services.template_renderer import build_scoring_context, render_template

logger = structlog.get_logger()


async def process_lead(
    db: AsyncSession,
    business: Business,
    lead: Lead,
) -> LeadScore:
    """Run the full processing pipeline on a lead.

    Args:
        db: Database session.
        business: The business the lead belongs to.
        lead: The lead to process.

    Returns:
        The created LeadScore record.
    """
    scoring_config = business.scoring_config

    # Build lead data dict for scoring
    lead_data = {
        "email": lead.email,
        "first_name": lead.first_name,
        "last_name": lead.last_name,
        "phone": lead.phone,
        "company": lead.company,
        "job_title": lead.job_title,
        "message": lead.message,
    }

    # Stage 1: Rule-based BANT scoring
    stage1_scores = score_lead(lead_data, scoring_config)
    logger.info(
        "Stage 1 scoring complete",
        lead_id=str(lead.id),
        scores=stage1_scores,
    )

    # Stage 2: AI scoring
    ai_result = await _run_ai_scoring(db, business, lead_data, stage1_scores)
    ai_adjustment = ai_result["ai_adjustment"]
    ai_reasoning = ai_result["ai_reasoning"]
    logger.info(
        "Stage 2 AI scoring complete",
        lead_id=str(lead.id),
        ai_adjustment=ai_adjustment,
    )

    # Composite score + qualification
    composite_score, qualification_result = qualify_lead(
        stage1_scores, scoring_config, ai_adjustment,
    )
    logger.info(
        "Qualification complete",
        lead_id=str(lead.id),
        composite_score=composite_score,
        qualification=qualification_result,
    )

    # Persist LeadScore
    lead_score = LeadScore(
        lead_id=lead.id,
        composite_score=composite_score,
        budget_score=stage1_scores["budget_score"],
        authority_score=stage1_scores["authority_score"],
        need_score=stage1_scores["need_score"],
        timeline_score=stage1_scores["timeline_score"],
        completeness_bonus=stage1_scores["completeness_bonus"],
        ai_adjustment=ai_adjustment,
        ai_reasoning=ai_reasoning,
        qualification_result=qualification_result,
    )
    db.add(lead_score)

    # Update lead status
    lead.status = "scored"
    await db.flush()

    # Audit: lead scored
    await log_event(
        db=db,
        business_id=business.id,
        lead_id=lead.id,
        event_type="lead_scored",
        event_data={
            "composite_score": composite_score,
            "qualification_result": qualification_result,
            "ai_adjustment": ai_adjustment,
        },
    )

    # CRM webhook (outbound)
    try:
        crm_sent = await send_crm_webhook(business, lead, lead_score)
        if crm_sent:
            await log_event(
                db=db,
                business_id=business.id,
                lead_id=lead.id,
                event_type="crm_webhook_sent",
                event_data={"url": business.crm_webhook_url},
            )
    except Exception:
        logger.exception("CRM webhook failed", lead_id=str(lead.id))

    # Route lead to team member
    team_member = await route_lead(
        db=db, business=business, lead=lead, composite_score=composite_score,
    )

    if team_member:
        await log_event(
            db=db,
            business_id=business.id,
            lead_id=lead.id,
            event_type="lead_routed",
            event_data={
                "team_member_id": str(team_member.id),
                "team_member_name": team_member.name,
            },
        )

    # Send auto-response email to the lead
    try:
        auto_result = await send_auto_response(
            db=db, business=business, lead=lead, score=lead_score,
        )
        if auto_result and auto_result.success:
            await log_event(
                db=db,
                business_id=business.id,
                lead_id=lead.id,
                event_type="email_sent",
                event_data={
                    "email_type": "auto_response",
                    "recipient": lead.email,
                    "message_id": auto_result.message_id,
                },
            )
        elif auto_result and not auto_result.success:
            await log_event(
                db=db,
                business_id=business.id,
                lead_id=lead.id,
                event_type="email_failed",
                event_data={
                    "email_type": "auto_response",
                    "recipient": lead.email,
                    "error": auto_result.error,
                },
            )
    except Exception:
        logger.exception("Auto-response email failed", lead_id=str(lead.id))

    # Send team notification if routed
    if team_member:
        try:
            notif_result = await send_team_notification(
                db=db,
                business=business,
                lead=lead,
                score=lead_score,
                team_member=team_member,
            )
            if notif_result and notif_result.success:
                await log_event(
                    db=db,
                    business_id=business.id,
                    lead_id=lead.id,
                    event_type="email_sent",
                    event_data={
                        "email_type": "team_notification",
                        "recipient": team_member.email,
                        "message_id": notif_result.message_id,
                    },
                )
            elif notif_result and not notif_result.success:
                await log_event(
                    db=db,
                    business_id=business.id,
                    lead_id=lead.id,
                    event_type="email_failed",
                    event_data={
                        "email_type": "team_notification",
                        "recipient": team_member.email,
                        "error": notif_result.error,
                    },
                )
        except Exception:
            logger.exception(
                "Team notification email failed", lead_id=str(lead.id),
            )

    return lead_score


async def _run_ai_scoring(
    db: AsyncSession,
    business: Business,
    lead_data: dict,
    stage1_scores: dict,
) -> dict:
    """Fetch the lead_scoring template and run AI scoring."""
    # Find the lead_scoring template
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.business_id == business.id,
            PromptTemplate.template_type == "lead_scoring",
            PromptTemplate.is_active.is_(True),
        ),
    )
    template = result.scalar_one_or_none()

    if not template:
        logger.warning("No lead_scoring template found, skipping AI scoring")
        return {
            "ai_adjustment": 0,
            "ai_reasoning": "No scoring template configured.",
            "detected_signals": [],
        }

    # Build context and render prompts
    context = build_scoring_context(lead_data, stage1_scores)
    system_prompt = render_template(template.system_prompt, context)
    user_prompt = render_template(template.user_prompt, context)

    # Call OpenAI
    return await ai_score_lead(
        lead_data=lead_data,
        stage1_scores=stage1_scores,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
    )
