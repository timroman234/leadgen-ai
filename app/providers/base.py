"""Base email provider abstraction."""

from dataclasses import dataclass
from typing import Protocol


@dataclass
class EmailResult:
    """Result of an email send attempt."""

    success: bool
    provider: str
    message_id: str | None = None
    error: str | None = None


class EmailProvider(Protocol):
    """Protocol that all email providers must implement."""

    provider_name: str

    async def send_email(
        self,
        to: str,
        subject: str,
        html_body: str,
        from_email: str,
        from_name: str,
    ) -> EmailResult: ...


def get_email_provider(business) -> EmailProvider:
    """Factory: return the correct provider based on business config."""
    provider_name = business.email_provider or "resend"

    if provider_name == "resend":
        from app.providers.resend_provider import ResendProvider
        return ResendProvider(business.email_config)

    if provider_name == "sendgrid":
        from app.providers.sendgrid_provider import SendGridProvider
        return SendGridProvider(business.email_config)

    if provider_name == "smtp":
        from app.providers.smtp_provider import SMTPProvider
        return SMTPProvider(business.email_config)

    raise ValueError(f"Unknown email provider: {provider_name}")
