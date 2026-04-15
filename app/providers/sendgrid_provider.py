"""SendGrid email provider implementation."""

import structlog
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Content, Email, Mail, To

from app.config import get_settings
from app.providers.base import EmailResult

logger = structlog.get_logger()


class SendGridProvider:
    """Send emails via the SendGrid API."""

    provider_name = "sendgrid"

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
        api_key = self._config.get("api_key") or getattr(settings, "sendgrid_api_key", "")

        if not api_key:
            logger.error("SendGrid API key not configured")
            return EmailResult(
                success=False,
                provider=self.provider_name,
                error="SendGrid API key not configured",
            )

        try:
            message = Mail(
                from_email=Email(from_email, from_name),
                to_emails=To(to),
                subject=subject,
                html_content=Content("text/html", html_body),
            )

            sg = SendGridAPIClient(api_key=api_key)
            response = sg.send(message)

            message_id = response.headers.get("X-Message-Id")

            logger.info(
                "Email sent via SendGrid",
                to=to,
                subject=subject,
                status_code=response.status_code,
                message_id=message_id,
            )

            return EmailResult(
                success=response.status_code in (200, 201, 202),
                provider=self.provider_name,
                message_id=message_id,
            )

        except Exception as e:
            logger.error("SendGrid send failed", error=str(e), to=to)
            return EmailResult(
                success=False,
                provider=self.provider_name,
                error=str(e),
            )
