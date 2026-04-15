import re

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.business import Business
from app.models.lead import Lead

HTML_TAG_PATTERN = re.compile(r"<[^>]+>")


def strip_html(value: str) -> str:
    return HTML_TAG_PATTERN.sub("", value)


def normalize_payload(
    raw_payload: dict,
    field_mapping: dict,
) -> tuple[dict, dict]:
    """Normalize a raw webhook payload into canonical fields.

    Returns (canonical_fields, custom_fields).
    """
    canonical = {}
    matched_keys: set[str] = set()

    for canonical_name, aliases in field_mapping.items():
        for alias in aliases:
            if alias in raw_payload:
                value = raw_payload[alias]
                if isinstance(value, str):
                    value = strip_html(value).strip()
                canonical[canonical_name] = value
                matched_keys.add(alias)
                break

    # Unmatched fields go to custom_fields
    custom_fields = {}
    for key, value in raw_payload.items():
        if key not in matched_keys:
            if isinstance(value, str):
                value = strip_html(value).strip()
            custom_fields[key] = value

    return canonical, custom_fields


async def create_lead(
    db: AsyncSession,
    business: Business,
    raw_payload: dict,
    source: str = "form",
) -> Lead:
    """Normalize the payload and create a Lead record."""
    canonical, custom_fields = normalize_payload(
        raw_payload=raw_payload,
        field_mapping=business.field_mapping,
    )

    email = canonical.get("email")
    if not email:
        raise ValueError("Email is required in the lead payload.")

    lead = Lead(
        business_id=business.id,
        source=source,
        raw_payload=raw_payload,
        email=email,
        first_name=canonical.get("first_name"),
        last_name=canonical.get("last_name"),
        phone=canonical.get("phone"),
        company=canonical.get("company"),
        job_title=canonical.get("job_title"),
        message=canonical.get("message"),
        custom_fields=custom_fields,
    )

    db.add(lead)
    await db.flush()
    return lead
