"""Transactional email through Resend (https://resend.com).

Resend is called over plain HTTPS, so no extra dependency is needed. Configure:

    RESEND_API_KEY   API key from the Resend dashboard (without it, the email is NOT sent)
    DEV_LOG_EMAILS   set to 1 for local development only: with no API key, print the full email
                     (including the reset link) to the log. Never enable it in production.
    EMAIL_FROM       sender, default "Nexova <onboarding@resend.dev>" (Resend's shared test sender,
                     which can only deliver to the email address of the Resend account owner)
    APP_BASE_URL     public URL of the web app, used to build links (default http://localhost:3000)
"""
from __future__ import annotations

import http.client
import json
import logging
import os
import urllib.error
import urllib.request

logger = logging.getLogger("nexova.email")

RESEND_URL = "https://api.resend.com/emails"


def app_base_url() -> str:
    return os.getenv("APP_BASE_URL", "http://localhost:3000").rstrip("/")


def _mask(address: str) -> str:
    """j***@example.com: enough to recognise in a log, not enough to identify a person."""
    name, _, domain = address.partition("@")
    return f"{name[:1]}***@{domain}" if domain else "***"


def send_email(to: str, subject: str, text: str, html: str | None = None) -> bool:
    """Send one email. Returns True when Resend accepted it. Never raises: callers run this in a
    background task, and a mail outage must not change the API response (it would reveal whether an
    address exists). Logs never contain the full address, the message body or provider response text."""
    api_key = os.getenv("RESEND_API_KEY")
    if not api_key:
        if os.getenv("DEV_LOG_EMAILS") == "1":
            # Explicit local-development opt-in: the body holds the live reset link.
            logger.warning("DEV_LOG_EMAILS: email NOT sent. To: %s | Subject: %s\n%s", to, subject, text)
        else:
            logger.warning("RESEND_API_KEY is not set; email to %s NOT sent (subject: %s).", _mask(to), subject)
        return False
    payload = {
        "from": os.getenv("EMAIL_FROM", "Nexova <onboarding@resend.dev>"),
        "to": [to],
        "subject": subject,
        "text": text,
        **({"html": html} if html else {}),
    }
    req = urllib.request.Request(
        RESEND_URL,
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            # Resend sits behind Cloudflare, which rejects the default Python-urllib agent.
            "User-Agent": "nexova-api/0.2",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as res:
            return 200 <= res.status < 300
    except urllib.error.HTTPError as err:
        logger.error("Resend rejected the email to %s (HTTP %s).", _mask(to), err.code)
    except (OSError, http.client.HTTPException) as err:
        # URLError, timeouts, resets and TLS failures are all OSError; log the type, not the text.
        logger.error("Could not send the email to %s: %s", _mask(to), type(err).__name__)
    return False


def send_password_reset_email(to: str, token: str, minutes: int) -> bool:
    link = f"{app_base_url()}/reset-password?token={token}"
    text = (
        "We received a request to reset your Nexova password.\n\n"
        f"Open this link to choose a new one (valid for {minutes} minutes, single use):\n{link}\n\n"
        "If you did not ask for this, you can ignore this email; your password stays the same."
    )
    html = (
        "<p>We received a request to reset your Nexova password.</p>"
        f'<p><a href="{link}">Choose a new password</a><br>'
        f"This link is valid for {minutes} minutes and works once.</p>"
        "<p>If you did not ask for this, you can ignore this email; your password stays the same.</p>"
    )
    return send_email(to, "Reset your Nexova password", text, html)
