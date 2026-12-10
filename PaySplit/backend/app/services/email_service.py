import aiosmtplib
from email.message import EmailMessage

from app.database import settings


async def send_verification_email(recipient: str, token: str):
    verification_link = (
        f"http://localhost:5173/verify-email?token={token}"
    )

    message = EmailMessage()
    message["From"] = settings.SMTP_USERNAME
    message["To"] = recipient
    message["Subject"] = "Verify your PaySplit email address"

    message.set_content(
        f"""
Hello,

Welcome to PaySplit!

Please verify your email address by clicking the link below:

{verification_link}

If you did not create a PaySplit account, you can ignore this email.

Regards,
PaySplit Team
"""
    )

    await aiosmtplib.send(
        message,
        sender=settings.SMTP_USERNAME,
        recipients=[recipient],
        hostname=settings.SMTP_SERVER,
        port=settings.SMTP_PORT,
        username=settings.SMTP_USERNAME,
        password=settings.SMTP_PASSWORD,
        start_tls=True,
        timeout=30,
    )

    return True
