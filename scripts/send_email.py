"""
send_email.py
--------------
Sends an article by email to a list of Gmail addresses using Gmail SMTP
(port 587, STARTTLS).

Environment variables
---------------------
EMAIL_ADDRESS   – Gmail address used as the sender.
EMAIL_PASSWORD  – Gmail App Password for the sender account.
"""

from __future__ import annotations

import os
import smtplib
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


def send_email(subject: str, body_markdown: str, recipients: list[str]) -> None:
    """Send *body_markdown* as a plain-text email to all *recipients*."""
    sender = os.environ.get("EMAIL_ADDRESS")
    password = os.environ.get("EMAIL_PASSWORD")

    if not sender:
        raise EnvironmentError("EMAIL_ADDRESS environment variable is not set.")
    if not password:
        raise EnvironmentError("EMAIL_PASSWORD environment variable is not set.")
    if not recipients:
        print("No recipients — skipping email send.")
        return

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.ehlo()
        server.starttls()
        server.login(sender, password)

        for recipient in recipients:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = sender
            msg["To"] = recipient
            msg.attach(MIMEText(body_markdown, "plain", "utf-8"))
            server.sendmail(sender, [recipient], msg.as_string())
            print(f"  ✓ Email sent to {recipient}")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(
            "Usage: python send_email.py '<subject>' '<body>' '<email1,email2,...>'",
            file=sys.stderr,
        )
        sys.exit(1)
    _subject = sys.argv[1]
    _body = sys.argv[2]
    _recipients = [r.strip() for r in sys.argv[3].split(",") if r.strip()]
    send_email(_subject, _body, _recipients)
