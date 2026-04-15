"""SMTP email provider implementation."""

import uuid
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import aiosmtplib
import structlog

from app.providers.base import EmailResult

logger = structlog.get_logger()


class SMTPProvider:
    """Send emails via SMTP."""

    provider_name = "smtp"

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
        host = self._config.get("host", "")
        port = self._config.get("port", 587)
        username = self._config.get("username", "")
        password = self._config.get("password", "")
        use_tls = self._config.get("use_tls", True)

        if not host:
            logger.error("SMTP host not configured")
            return EmailResult(
                success=False,
                provider=self.provider_name,
                error="SMTP host not configured",
            )

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{from_name} <{from_email}>"
            msg["To"] = to
            message_id = f"<{uuid.uuid4()}@{host}>"
            msg["Message-ID"] = message_id

            msg.attach(MIMEText(html_body, "html"))

            await aiosmtplib.send(
                msg,
                hostname=host,
                port=port,
                username=username or None,
                password=password or None,
                use_tls=use_tls,
                timeout=30,
            )

            logger.info(
                "Email sent via SMTP",
                to=to,
                subject=subject,
                host=host,
            )

            return EmailResult(
                success=True,
                provider=self.provider_name,
                message_id=message_id,
            )

        except Exception as e:
            logger.error("SMTP send failed", error=str(e), to=to, host=host)
            return EmailResult(
                success=False,
                provider=self.provider_name,
                error=str(e),
            )
