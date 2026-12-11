"""Transactional email through Resend (https://resend.com).

Resend is called over plain HTTPS, so no extra dependency is needed. Configure:

    RESEND_API_KEY   API key from the Resend dashboard (without it, emails are only logged)
    EMAIL_FROM       sender, default "Nexova <onboarding@resend.dev>" (Resend's shared test sender,
                     which can only deliver to the email address of the Resend account owner)
    APP_BASE_URL     public URL of the web app, used to build links (default http://localhost:3000)
"""
from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request

logger = logging.getLogger("nexova.email")

RESEND_URL = "https://api.resend.com/emails"


def app_base_url() -> str:
    return os.getenv("APP_BASE_URL", "http://localhost:3000").rstrip("/")


def send_email(to: str, subject: str, text: str, html: str | None = None) -> bool:
    """Send one email. Returns True when Resend accepted it. Never raises: callers run this in a
    background task, and a mail outage must not change the API response (it would reveal whether an
    address exists)."""
    api_key = os.getenv("RESEND_API_KEY")
    if not api_key:
        # Development fallback: no key configured, so print the message instead of sending it.
        logger.warning("RESEND_API_KEY is not set; email NOT sent. To: %s | Subject: %s\n%s", to, subject, text)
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
        logger.error("Resend rejected the email (HTTP %s): %s", err.code, err.read().decode(errors="replace")[:300])
    except (urllib.error.URLError, TimeoutError) as err:
        logger.error("Could not reach Resend: %s", err)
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
