"""Outbound CRM webhook on lead qualification."""

import httpx
import structlog

from app.models.business import Business
from app.models.lead import Lead, LeadScore

logger = structlog.get_logger()


async def send_crm_webhook(
    business: Business,
    lead: Lead,
    score: LeadScore,
) -> bool:
    """POST lead data to the configured CRM webhook URL.

    Returns True on success, False on failure.
    """
    url = business.crm_webhook_url
    if not url:
        return False

    payload = {
        "event": "lead.qualified",
        "lead": {
            "id": str(lead.id),
            "email": lead.email,
            "first_name": lead.first_name,
            "last_name": lead.last_name,
            "phone": lead.phone,
            "company": lead.company,
            "job_title": lead.job_title,
            "message": lead.message,
            "source_url": lead.source_url,
            "status": lead.status,
        },
        "score": {
            "composite_score": score.composite_score,
            "qualification_result": score.qualification_result,
            "budget_score": score.budget_score,
            "authority_score": score.authority_score,
            "need_score": score.need_score,
            "timeline_score": score.timeline_score,
            "ai_adjustment": score.ai_adjustment,
            "ai_reasoning": score.ai_reasoning,
        },
        "business": {
            "id": str(business.id),
            "name": business.name,
            "slug": business.slug,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()

        logger.info(
            "CRM webhook sent",
            url=url,
            lead_id=str(lead.id),
            status_code=response.status_code,
        )
        return True

    except httpx.HTTPStatusError as e:
        logger.error(
            "CRM webhook HTTP error",
            url=url,
            lead_id=str(lead.id),
            status_code=e.response.status_code,
            body=e.response.text[:500],
        )
        return False

    except Exception as e:
        logger.error(
            "CRM webhook failed",
            url=url,
            lead_id=str(lead.id),
            error=str(e),
        )
        return False
