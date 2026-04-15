"""Business configuration endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_business, get_db
from app.config import get_settings
from app.models.business import Business
from app.providers.base import get_email_provider
from app.schemas.business import BusinessResponse, BusinessUpdate

router = APIRouter()


@router.get("/api/v1/business", response_model=BusinessResponse)
async def get_business_config(
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> BusinessResponse:
    return BusinessResponse.model_validate(business)


@router.put("/api/v1/business", response_model=BusinessResponse)
async def update_business_config(
    body: BusinessUpdate,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> BusinessResponse:
    if body.name is not None:
        business.name = body.name
    if body.email_provider is not None:
        business.email_provider = body.email_provider
    if body.email_config is not None:
        business.email_config = body.email_config
    if body.scoring_config is not None:
        business.scoring_config = body.scoring_config
    if body.field_mapping is not None:
        business.field_mapping = body.field_mapping
    if body.timezone is not None:
        business.timezone = body.timezone
    if body.crm_webhook_url is not None:
        business.crm_webhook_url = body.crm_webhook_url

    await db.flush()
    await db.refresh(business)
    return BusinessResponse.model_validate(business)


@router.post("/api/v1/business/test-email", status_code=status.HTTP_200_OK)
async def test_email(
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> dict:
    """Send a test email using the business's configured email provider."""
    settings = get_settings()
    provider = get_email_provider(business)

    from_email = (
        business.email_config.get("from_email")
        or settings.default_from_email
    )
    from_name = (
        business.email_config.get("from_name")
        or settings.default_from_name
    )

    # Send to the first address in email_config, or a default
    test_recipient = business.email_config.get("test_email", from_email)

    result = await provider.send_email(
        to=test_recipient,
        subject=f"Test email from {business.name}",
        html_body=(
            f"<h2>Test Email</h2>"
            f"<p>This is a test email from <strong>{business.name}</strong> "
            f"using the <strong>{provider.provider_name}</strong> provider.</p>"
            f"<p>If you received this, your email configuration is working.</p>"
        ),
        from_email=from_email,
        from_name=from_name,
    )

    if not result.success:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Email send failed: {result.error}",
        )

    return {
        "status": "sent",
        "provider": result.provider,
        "message_id": result.message_id,
        "recipient": test_recipient,
    }
