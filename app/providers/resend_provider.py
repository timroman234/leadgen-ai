"""Resend email provider implementation."""

import structlog
import resend

from app.config import get_settings
from app.providers.base import EmailResult

logger = structlog.get_logger()


class ResendProvider:
    """Send emails via the Resend API."""

    provider_name = "resend"

    def __init__(self, email_config: dict | None = None):
        self._config = email_config or {}

    async def send_email(
        self,
        to: str,
        subject: str,
        html_body: str,
        from_email: str,
        from_name: str,
    ) -> EmailResult:
        settings = get_settings()
        api_key = self._config.get("api_key") or settings.resend_api_key

        if not api_key:
            logger.error("Resend API key not configured")
            return EmailResult(
                success=False,
                provider=self.provider_name,
                error="Resend API key not configured",
            )

        resend.api_key = api_key

        try:
            result = resend.Emails.send(
                {
                    "from": f"{from_name} <{from_email}>",
                    "to": [to],
                    "subject": subject,
                    "html": html_body,
                },
            )

            message_id = result.get("id") if isinstance(result, dict) else getattr(result, "id", None)

            logger.info(
                "Email sent via Resend",
                to=to,
                subject=subject,
                message_id=message_id,
            )

            return EmailResult(
                success=True,
                provider=self.provider_name,
                message_id=message_id,
            )

        except Exception as e:
            logger.error("Resend send failed", error=str(e), to=to)
            return EmailResult(
                success=False,
                provider=self.provider_name,
                error=str(e),
            )
