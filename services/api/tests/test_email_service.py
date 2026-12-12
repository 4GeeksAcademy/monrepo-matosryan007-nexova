import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import email_service  # noqa: E402


def test_without_a_key_nothing_sensitive_is_logged(monkeypatch, caplog):
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.delenv("DEV_LOG_EMAILS", raising=False)
    with caplog.at_level(logging.WARNING, logger="nexova.email"):
        assert email_service.send_password_reset_email("jane.doe@example.com", "SECRET-TOKEN", 15) is False
    assert "SECRET-TOKEN" not in caplog.text and "reset-password" not in caplog.text
    assert "jane.doe" not in caplog.text and "j***@example.com" in caplog.text


def test_dev_flag_prints_the_link_on_purpose(monkeypatch, caplog):
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.setenv("DEV_LOG_EMAILS", "1")
    with caplog.at_level(logging.WARNING, logger="nexova.email"):
        email_service.send_password_reset_email("jane.doe@example.com", "SECRET-TOKEN", 15)
    assert "SECRET-TOKEN" in caplog.text


def test_send_never_raises_on_network_failures_and_logs_no_details(monkeypatch, caplog):
    monkeypatch.setenv("RESEND_API_KEY", "key-123")
    for exc in (ConnectionResetError("boom key-123"), TimeoutError("slow"), email_service.http.client.RemoteDisconnected("gone")):
        def fail(*a, _e=exc, **k):
            raise _e
        monkeypatch.setattr(email_service.urllib.request, "urlopen", fail)
        with caplog.at_level(logging.ERROR, logger="nexova.email"):
            assert email_service.send_email("jane.doe@example.com", "s", "t") is False
    assert "key-123" not in caplog.text and "jane.doe" not in caplog.text
