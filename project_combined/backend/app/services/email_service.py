"""
Transactional email service. Wraps fastapi-mail so Celery tasks and
services never construct SMTP messages directly.
"""
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_conf = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_SERVER=settings.MAIL_SERVER,
    MAIL_STARTTLS=settings.MAIL_STARTTLS,
    MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
    USE_CREDENTIALS=bool(settings.MAIL_USERNAME),
    VALIDATE_CERTS=True,
)


async def send_email(to: str, subject: str, html_body: str) -> None:
    if not settings.MAIL_USERNAME:
        # Dev/test environments without SMTP configured: log instead of failing.
        logger.info("email_skipped_no_smtp", to=to, subject=subject)
        return
    try:
        message = MessageSchema(
            subject=subject, recipients=[to], body=html_body, subtype=MessageType.html
        )
        fm = FastMail(_conf)
        await fm.send_message(message)
        logger.info("email_sent", to=to, subject=subject)
    except Exception as exc:  # noqa: BLE001 - email must never crash the request
        logger.error("email_send_failed", to=to, error=str(exc))


def send_direct_verification_email(
    to_email: str,
    code: str,
    smtp_user: str | None = None,
    smtp_pass: str | None = None,
) -> tuple[bool, str]:
    """Attempt direct SMTP transmission to Gmail or configured mail server."""
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    username = smtp_user or settings.MAIL_USERNAME
    password = smtp_pass or settings.MAIL_PASSWORD
    server_host = settings.MAIL_SERVER or "smtp.gmail.com"
    server_port = settings.MAIL_PORT or 587

    # If sender is a Gmail account or default gmail smtp is needed:
    if not username and not password:
        logger.info("smtp_credentials_empty", recipient=to_email, code=code)
        return False, "SMTP credentials not configured. Using local secure verification."

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"Your Repurpose AI Verification Code: {code}"
        msg["From"] = f"Repurpose AI <{username}>"
        msg["To"] = to_email

        html = f"""
        <html>
          <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background-color: #0b0f19; color: #f8fafc; padding: 40px 20px;">
            <div style="max-width: 540px; margin: 0 auto; background: #111827; border: 1px solid #1f2937; border-radius: 16px; padding: 32px; box-shadow: 0 10px 30px rgba(0,0,0,0.5);">
              <div style="text-align: center; margin-bottom: 24px;">
                <h1 style="font-size: 22px; font-weight: 700; color: #818cf8; margin: 0;">Repurpose AI</h1>
                <p style="font-size: 13px; color: #94a3b8; margin-top: 4px;">Email Verification Code</p>
              </div>
              <p style="font-size: 15px; line-height: 1.6; color: #e2e8f0;">
                Hello,
              </p>
              <p style="font-size: 15px; line-height: 1.6; color: #cbd5e1;">
                We received a request to verify your Gmail address (<strong>{to_email}</strong>) for Repurpose AI.
              </p>
              <div style="margin: 28px 0; padding: 20px; background: #1e1b4b; border: 1px solid #4338ca; border-radius: 12px; text-align: center;">
                <p style="font-size: 12px; text-transform: uppercase; letter-spacing: 2px; color: #a5b4fc; margin: 0 0 8px 0; font-weight: 600;">Your 6-Digit Verification Code</p>
                <span style="font-family: monospace; font-size: 36px; font-weight: 800; letter-spacing: 8px; color: #ffffff;">{code}</span>
              </div>
              <p style="font-size: 13px; color: #94a3b8; line-height: 1.5;">
                Enter this code on the verification screen to confirm your email and set your new password. This code will expire in <strong>15 minutes</strong>.
              </p>
              <p style="font-size: 12px; color: #64748b; margin-top: 24px; border-top: 1px solid #1f2937; padding-top: 16px;">
                If you did not request this verification, please disregard this email. Your account remains secure.
              </p>
            </div>
          </body>
        </html>
        """
        msg.attach(MIMEText(html, "html"))

        smtp = smtplib.SMTP(server_host, server_port, timeout=12)
        smtp.ehlo()
        smtp.starttls()
        smtp.login(username, password)
        smtp.sendmail(username, [to_email], msg.as_string())
        smtp.quit()
        logger.info("direct_smtp_sent_successfully", recipient=to_email)
        return True, f"Verification code successfully sent to {to_email} via Gmail SMTP."
    except Exception as exc:
        logger.error("direct_smtp_send_failed", recipient=to_email, error=str(exc))
        return False, f"SMTP dispatch error: {str(exc)}"


def render_welcome_email(name: str) -> str:
    return f"""
    <div style="font-family: Arial, sans-serif;">
      <h2>Welcome to Repurpose AI, {name}! 🎉</h2>
      <p>Your account is ready. Upload your first video or podcast and let our
      AI turn it into blogs, captions, hashtags, translations and social posts
      in minutes.</p>
    </div>
    """


def render_password_reset_email(reset_link: str) -> str:
    return f"""
    <div style="font-family: Arial, sans-serif;">
      <h2>Reset your password</h2>
      <p>Click the link below to reset your password. This link expires in
      30 minutes.</p>
      <p><a href="{reset_link}">{reset_link}</a></p>
      <p>If you didn't request this, you can safely ignore this email.</p>
    </div>
    """


def render_job_completed_email(job_type: str, content_title: str) -> str:
    return f"""
    <div style="font-family: Arial, sans-serif;">
      <h2>Your {job_type.replace('_', ' ')} is ready ✅</h2>
      <p>We finished processing "<strong>{content_title}</strong>". Log in to
      your dashboard to view and export the result.</p>
    </div>
    """
