
import os
import logging
import smtplib
import ssl

from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
EMAIL_FROM = os.getenv("EMAIL_FROM") or os.getenv("SMTP_FROM")

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:5173"
)


def send_email(
    recipient: str,
    subject: str,
    text_content: str,
    html_content: str
) -> None:

    if not all([
        SMTP_USERNAME,
        SMTP_PASSWORD,
        EMAIL_FROM
    ]):
        raise RuntimeError(
            "Email configuration is incomplete. Check backend .env"
        )

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = EMAIL_FROM
    message["To"] = recipient

    message.set_content(text_content)
    message.add_alternative(
        html_content,
        subtype="html"
    )

    try:
        context = ssl.create_default_context()

        with smtplib.SMTP(
            SMTP_HOST,
            SMTP_PORT,
            timeout=20
        ) as server:

            server.ehlo()
            server.starttls(context=context)
            server.ehlo()

            server.login(
                SMTP_USERNAME,
                SMTP_PASSWORD
            )

            server.send_message(message)

        logger.info(
            "Email sent successfully to %s",
            recipient
        )

    except (smtplib.SMTPException, OSError):
        logger.exception("Email delivery failed")
        raise RuntimeError(
            "Unable to send email. Please try again later."
        )


def send_otp_email(
    recipient: str,
    otp: str,
    purpose: str
) -> None:

    purposes = {
        "registration": "Verify your Twiggy Genie account",
        "password_reset": "Reset your Twiggy Genie password",
        "password_change": "Confirm your password change"
    }

    subject = purposes.get(
        purpose,
        "Your Twiggy Genie verification code"
    )

    text_content = (
        f"Your Twiggy Genie OTP is: {otp}\n\n"
        "This OTP expires in 5 minutes.\n"
        "Do not share this code with anyone."
    )

    html_content = f"""
    <div style="font-family: Arial, sans-serif;">
        <h2>Twiggy Genie Verification</h2>
        <p>Your verification code is:</p>
        <h1 style="letter-spacing: 8px;">{otp}</h1>
        <p>This OTP expires in 5 minutes.</p>
        <p>Do not share this code with anyone.</p>
    </div>
    """

    send_email(
        recipient,
        subject,
        text_content,
        html_content
    )
