"""Email service for auto-responses and team notifications."""

import asyncio

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.business import Business
from app.models.email_log import EmailLog
from app.models.lead import Lead, LeadScore
from app.models.prompt_template import PromptTemplate
from app.models.team_member import TeamMember
from app.providers.base import EmailResult, get_email_provider
from app.services.ai_scoring import ai_generate_email
from app.services.template_renderer import build_template_context, render_template

logger = structlog.get_logger()

# Mapping from qualification tier to template type
_TIER_TEMPLATE_MAP = {
    "hot": "auto_response_hot",
    "warm": "auto_response_warm",
    "cold": "auto_response_cold",
}


async def _send_with_retry(provider, *, to, subject, html_body, from_email, from_name, max_retries=3) -> EmailResult:
    """Send email with exponential backoff retries."""
    last_result = None
    for attempt in range(max_retries):
        result = await provider.send_email(
            to=to, subject=subject, html_body=html_body,
            from_email=from_email, from_name=from_name,
        )
        if result.success:
            return result
        last_result = result
        if attempt < max_retries - 1:
            delay = 2 ** attempt  # 1s, 2s
            logger.warning(
                "Email send failed, retrying",
                attempt=attempt + 1,
                delay=delay,
                error=result.error,
            )
            await asyncio.sleep(delay)
    return last_result  # type: ignore[return-value]


async def send_auto_response(
    db: AsyncSession,
    business: Business,
    lead: Lead,
    score: LeadScore,
) -> EmailResult | None:
    """Send an auto-response email to the lead based on qualification tier.

    Returns the EmailResult, or None if no template found or tier is disqualified.
    """
    tier = score.qualification_result
    template_type = _TIER_TEMPLATE_MAP.get(tier)

    if not template_type:
        logger.info("No auto-response for tier", tier=tier, lead_id=str(lead.id))
        return None

    # Fetch the active template for this tier
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.business_id == business.id,
            PromptTemplate.template_type == template_type,
            PromptTemplate.is_active.is_(True),
        ),
    )
    template = result.scalar_one_or_none()

    if not template:
        logger.warning(
            "No active template for auto-response",
            template_type=template_type,
            business_id=str(business.id),
        )
        return None

    # Build context and render prompts for AI email generation
    context = build_template_context(lead=lead, score=score, business=business)
    system_prompt = render_template(template.system_prompt, context)
    user_prompt = render_template(template.user_prompt, context)

    # Generate email body via AI
    email_body = await ai_generate_email(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
    )

    # Wrap in HTML
    html_body = _wrap_html_email(email_body, business.name)

    # Send via provider
    settings = get_settings()
    provider = get_email_provider(business)
    subject = f"Thank you for contacting {business.name}"

    from_email = (
        business.email_config.get("from_email")
        or settings.default_from_email
    )
    from_name = (
        business.email_config.get("from_name")
        or settings.default_from_name
    )

    email_result = await _send_with_retry(
        provider,
        to=lead.email,
        subject=subject,
        html_body=html_body,
        from_email=from_email,
        from_name=from_name,
    )

    # Log the email
    await _log_email(
        db=db,
        lead_id=lead.id,
        business_id=business.id,
        email_type="auto_response",
        recipient=lead.email,
        subject=subject,
        body_html=html_body,
        result=email_result,
    )

    return email_result


async def send_team_notification(
    db: AsyncSession,
    business: Business,
    lead: Lead,
    score: LeadScore,
    team_member: TeamMember,
) -> EmailResult | None:
    """Send a notification email to the assigned team member."""
    # Fetch the team_notification template
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.business_id == business.id,
            PromptTemplate.template_type == "team_notification",
            PromptTemplate.is_active.is_(True),
        ),
    )
    template = result.scalar_one_or_none()

    if not template:
        logger.warning(
            "No active team_notification template",
            business_id=str(business.id),
        )
        return None

    # Build context and render
    context = build_template_context(
        lead=lead, score=score, business=business, team_member=team_member,
    )
    system_prompt = render_template(template.system_prompt, context)
    user_prompt = render_template(template.user_prompt, context)

    # Generate notification body via AI
    notification_body = await ai_generate_email(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
    )

    html_body = _wrap_html_email(notification_body, business.name)

    settings = get_settings()
    provider = get_email_provider(business)
    subject = (
        f"[{score.qualification_result.upper()}] "
        f"New lead: {lead.first_name or ''} {lead.last_name or ''} "
        f"— {lead.company or 'Unknown Company'}"
    )

    from_email = (
        business.email_config.get("from_email")
        or settings.default_from_email
    )
    from_name = (
        business.email_config.get("from_name")
        or settings.default_from_name
    )

    email_result = await _send_with_retry(
        provider,
        to=team_member.email,
        subject=subject,
        html_body=html_body,
        from_email=from_email,
        from_name=from_name,
    )

    # Log the email
    await _log_email(
        db=db,
        lead_id=lead.id,
        business_id=business.id,
        email_type="team_notification",
        recipient=team_member.email,
        subject=subject,
        body_html=html_body,
        result=email_result,
    )

    return email_result


async def _log_email(
    db: AsyncSession,
    lead_id,
    business_id,
    email_type: str,
    recipient: str,
    subject: str,
    body_html: str,
    result: EmailResult,
) -> None:
    """Persist an email log record."""
    log = EmailLog(
        lead_id=lead_id,
        business_id=business_id,
        email_type=email_type,
        recipient=recipient,
        subject=subject,
        body_html=body_html,
        provider=result.provider,
        provider_message_id=result.message_id,
        status="sent" if result.success else "failed",
        error_message=result.error,
    )
    db.add(log)
    await db.flush()


def _wrap_html_email(body_text: str, business_name: str) -> str:
    """Wrap plain-text email body in a responsive HTML template."""
    # Convert newlines to <br> for plain-text content
    body_html = body_text.replace("\n", "<br>\n")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Email from {business_name}</title>
</head>
<body style="margin:0;padding:0;background-color:#f4f4f4;font-family:Arial,Helvetica,sans-serif;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#f4f4f4;">
<tr><td align="center" style="padding:20px 0;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0"
       style="background-color:#ffffff;border-radius:8px;overflow:hidden;max-width:600px;width:100%;">
  <tr>
    <td style="background-color:#0f62fe;padding:24px 32px;">
      <h1 style="margin:0;color:#ffffff;font-size:20px;font-weight:600;">
        {business_name}
      </h1>
    </td>
  </tr>
  <tr>
    <td style="padding:32px;color:#333333;font-size:15px;line-height:1.6;">
      {body_html}
    </td>
  </tr>
  <tr>
    <td style="padding:16px 32px;background-color:#f8f8f8;color:#888888;font-size:12px;text-align:center;">
      &copy; {business_name} &bull; This is an automated message
    </td>
  </tr>
</table>
</td></tr>
</table>
</body>
</html>"""
