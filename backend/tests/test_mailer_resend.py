import base64
import os
import sys

from flask import Flask

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mailer


def test_send_mail_uses_resend_api_and_encodes_attachments(monkeypatch):
    app = Flask(__name__)
    app.config.update(RESEND_API_KEY="re_test", RESEND_FROM="UpStep <team@example.com>", EMAIL_DAILY_LIMIT=0)
    calls = []
    outbox = []

    class Response:
        def raise_for_status(self):
            pass

    def post(url, **kwargs):
        calls.append((url, kwargs))
        return Response()

    monkeypatch.setattr(mailer.requests, "post", post)
    monkeypatch.setattr(mailer.db, "run", lambda *args: outbox.append(args))

    with app.app_context():
        status = mailer.send_mail(
            "student@example.com", "Welcome", "Login details",
            attachments=[("resume.pdf", "application/pdf", b"%PDF sample")],
        )

    assert status == "sent"
    url, request = calls[0]
    assert url == "https://api.resend.com/emails"
    assert request["headers"]["Authorization"] == "Bearer re_test"
    assert request["json"]["to"] == ["student@example.com"]
    assert request["json"]["text"] == "Login details"
    assert request["json"]["attachments"] == [{
        "filename": "resume.pdf",
        "content": base64.b64encode(b"%PDF sample").decode("ascii"),
    }]
    assert outbox[0][1][3] == "sent"


def test_resend_failure_is_recorded_as_failed(monkeypatch):
    app = Flask(__name__)
    app.config.update(RESEND_API_KEY="re_test", RESEND_FROM="UpStep <team@example.com>", EMAIL_DAILY_LIMIT=0)
    outbox = []

    class Response:
        def raise_for_status(self):
            raise mailer.requests.HTTPError("provider rejected request")

    monkeypatch.setattr(mailer.requests, "post", lambda *args, **kwargs: Response())
    monkeypatch.setattr(mailer.db, "run", lambda *args: outbox.append(args))

    with app.app_context():
        status = mailer.send_mail("student@example.com", "Welcome", "Login details")

    assert status == "failed"
    assert outbox[0][1][3] == "failed"


def test_send_mail_uses_email_webhook_over_resend_and_smtp(monkeypatch):
    app = Flask(__name__)
    app.config.update(
        EMAIL_WEBHOOK_URL="https://script.google.com/macros/s/test/exec",
        EMAIL_WEBHOOK_SECRET="sec_123",
        RESEND_API_KEY="re_test",
        RESEND_FROM="UpStep <team@example.com>",
        SMTP_HOST="smtp.gmail.com",
        EMAIL_DAILY_LIMIT=0,
    )
    calls = []
    outbox = []

    class Response:
        headers = {"Content-Type": "application/json"}

        def raise_for_status(self):
            pass

        def json(self):
            return {"ok": True}

    def post(url, **kwargs):
        calls.append((url, kwargs))
        return Response()

    monkeypatch.setattr(mailer.requests, "post", post)
    monkeypatch.setattr(mailer.db, "run", lambda *args: outbox.append(args))

    with app.app_context():
        status = mailer.send_mail(
            "student@example.com", "Offer", "Welcome aboard",
            attachments=[("invite.ics", "text/calendar", b"BEGIN:VCALENDAR")],
        )

    assert status == "sent"
    url, req = calls[0]
    assert url == "https://script.google.com/macros/s/test/exec"
    assert req["json"]["to"] == "student@example.com"
    assert req["json"]["subject"] == "Offer"
    assert req["json"]["body"] == "Welcome aboard"
    assert req["json"]["secret"] == "sec_123"
    assert req["json"]["attachments"] == [{
        "filename": "invite.ics",
        "mime": "text/calendar",
        "content": base64.b64encode(b"BEGIN:VCALENDAR").decode("ascii"),
    }]
    assert outbox[0][1][3] == "sent"


def test_email_webhook_json_error_and_html_login_are_marked_failed(monkeypatch):
    app = Flask(__name__)
    app.config.update(EMAIL_WEBHOOK_URL="https://script.google.com/macros/s/test/exec", EMAIL_DAILY_LIMIT=0)
    outbox = []

    class JsonErrorResponse:
        headers = {"Content-Type": "application/json"}

        def raise_for_status(self):
            pass

        def json(self):
            return {"ok": False, "error": "Unauthorized"}

    class HtmlResponse:
        headers = {"Content-Type": "text/html; charset=utf-8"}

        def raise_for_status(self):
            pass

    responses = iter([JsonErrorResponse(), HtmlResponse()])
    monkeypatch.setattr(mailer.requests, "post", lambda *args, **kwargs: next(responses))
    monkeypatch.setattr(mailer.db, "run", lambda *args: outbox.append(args))

    with app.app_context():
        assert mailer.send_mail("a@example.com", "Subj", "Body") == "failed"
        assert mailer.send_mail("b@example.com", "Subj", "Body") == "failed"

    assert [row[1][3] for row in outbox] == ["failed", "failed"]
