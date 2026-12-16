from email.message import EmailMessage
import logging
import smtplib

from app.core.config import settings

logger = logging.getLogger("uvicorn.error")


class EmailService:
    """Reusable OOP SMTP email service for transactional emails."""

    def send_email(
        self,
        *,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> None:
        if not settings.SMTP_HOST or not settings.SMTP_USER or not settings.SMTP_PASSWORD:
            logger.warning(
                "SMTP is not configured; skipping email to %s (%s).",
                to_email,
                subject,
            )
            return

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
        msg["To"] = to_email
        msg.set_content(text_body)
        msg.add_alternative(html_body, subtype="html")

        try:
            if settings.SMTP_PORT == 465:
                with smtplib.SMTP_SSL(
                    settings.SMTP_HOST, settings.SMTP_PORT, timeout=15
                ) as server:
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(
                    settings.SMTP_HOST, settings.SMTP_PORT, timeout=15
                ) as server:
                    if settings.SMTP_USE_TLS or settings.SMTP_PORT == 587:
                        server.starttls()
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                    server.send_message(msg)
            logger.info("Email sent to %s (%s).", to_email, subject)
        except Exception as exc:
            logger.error("Failed to send email to %s: %s", to_email, exc)

    def send_password_reset_email(
        self,
        *,
        to_email: str,
        full_name: str,
        reset_link: str,
    ) -> None:
        subject = "Reset your TutionWorld password"
        text_body = (
            f"Hi {full_name},\n\n"
            "We received a request to reset your TutionWorld password.\n"
            f"Open this link to set a new password (valid for {settings.RESET_TOKEN_EXPIRE_MINUTES} minutes):\n"
            f"{reset_link}\n\n"
            "If you did not request this, you can safely ignore this email.\n"
        )
        html_body = f"""
        <div style="font-family: Arial, sans-serif; max-width: 560px; margin: 0 auto; padding: 24px; color: #0f172a;">
          <h2 style="margin: 0 0 12px; color: #0b4fdb;">TutionWorld</h2>
          <p style="font-size: 14px; line-height: 1.6;">Hi <strong>{full_name}</strong>,</p>
          <p style="font-size: 14px; line-height: 1.6;">
            We received a request to reset your password. Click the button below to choose a new password:
          </p>
          <p style="margin: 24px 0;">
            <a href="{reset_link}"
               style="display: inline-block; background: #0b4fdb; color: #ffffff; text-decoration: none;
                      padding: 12px 24px; border-radius: 10px; font-weight: 600; font-size: 14px;">
              Reset Password
            </a>
          </p>
          <p style="font-size: 12px; color: #64748b; line-height: 1.6;">
            This link expires in {settings.RESET_TOKEN_EXPIRE_MINUTES} minutes. If you didn&apos;t request a password reset, you can safely ignore this email.
          </p>
        </div>
        """
        self.send_email(
            to_email=to_email,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )
