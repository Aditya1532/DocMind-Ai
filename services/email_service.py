import os
import re
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

from config import (
    EMAIL_HOST,
    EMAIL_PASSWORD,
    EMAIL_PORT,
    EMAIL_USER,
    OUTBOX_FOLDER
)


PLACEHOLDER_VALUES = {
    "",
    "your_email@gmail.com",
    "your_app_password_here",
    None
}


def send_email(receiver_email, subject, message_body):
    receiver_email = (receiver_email or "").strip()

    if not _is_valid_email(receiver_email):
        return {
            "ok": False,
            "mode": "invalid",
            "message": "Please enter a valid receiver email address.",
            "preview_path": None
        }

    if not _smtp_is_configured():
        preview_path = _save_email_preview(
            receiver_email,
            subject,
            message_body,
            "SMTP credentials are not configured."
        )

        return {
            "ok": True,
            "mode": "preview",
            "message": "SMTP is not configured, so an email preview was saved for the demo.",
            "preview_path": preview_path
        }

    try:
        message = MIMEMultipart()
        message["From"] = formataddr(("DocuMind AI", EMAIL_USER))
        message["To"] = receiver_email
        message["Subject"] = subject
        message.attach(MIMEText(message_body, "plain", "utf-8"))

        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT, timeout=20) as server:
            server.starttls()
            server.login(EMAIL_USER, EMAIL_PASSWORD)
            server.send_message(message)

        return {
            "ok": True,
            "mode": "sent",
            "message": "Email sent successfully.",
            "preview_path": None
        }

    except Exception as error:
        preview_path = _save_email_preview(
            receiver_email,
            subject,
            message_body,
            f"SMTP send failed: {error}"
        )

        return {
            "ok": True,
            "mode": "preview",
            "message": "Live email failed, so a demo email preview was saved instead.",
            "preview_path": preview_path
        }


def _smtp_is_configured():
    return (
        EMAIL_USER not in PLACEHOLDER_VALUES and
        EMAIL_PASSWORD not in PLACEHOLDER_VALUES
    )


def _is_valid_email(email):
    return bool(
        re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email or "")
    )


def _save_email_preview(receiver_email, subject, message_body, reason):
    os.makedirs(OUTBOX_FOLDER, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_receiver = re.sub(r"[^a-zA-Z0-9_.-]", "_", receiver_email)
    filename = f"email_preview_{timestamp}_{safe_receiver}.txt"
    file_path = os.path.join(OUTBOX_FOLDER, filename)

    with open(file_path, "w", encoding="utf-8") as file:
        file.write(
            f"To: {receiver_email}\n"
            f"Subject: {subject}\n"
            f"Mode: Preview\n"
            f"Reason: {reason}\n"
            "\n"
            f"{message_body}"
        )

    return file_path
