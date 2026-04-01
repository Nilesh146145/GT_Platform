import smtplib
from email.message import EmailMessage

from app.core.config import get_settings


settings = get_settings()


class EmailService:
    def send_otp_email(self, *, to_email: str, code: str, purpose: str) -> None:
        if not settings.smtp_host or not settings.smtp_from_email:
            raise ValueError("SMTP email is not configured")

        subject = "Your Glimmora verification code"
        body = (
            "Your verification code is:\n\n"
            f"{code}\n\n"
            f"Purpose: {purpose}\n"
            "This code expires in 10 minutes.\n\n"
            "If you did not request this, you can ignore this email."
        )

        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = settings.smtp_from_email
        message["To"] = to_email
        message.set_content(body)

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_username and settings.smtp_password:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(message)
