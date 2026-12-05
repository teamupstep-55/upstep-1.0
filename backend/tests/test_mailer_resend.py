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


def test_html_card_and_offer_letter_include_marks_and_shortlist(monkeypatch):
    app = Flask(__name__)
    app.config.update(RESEND_API_KEY="re_test", RESEND_FROM="UpStep <team@example.com>", EMAIL_DAILY_LIMIT=0)
    calls = []

    class Ok:
        def raise_for_status(self):
            pass

    monkeypatch.setattr(mailer.requests, "post", lambda url, **kwargs: (calls.append(kwargs["json"]) or Ok()))
    monkeypatch.setattr(mailer.db, "run", lambda *args: None)

    offer_html = mailer.render_offer_letter_html(
        company="UpStep", name="Lily Shah", role="Backend Developer (Python)", months=3,
        email="lily@yopmail.com", ref="OFR-00014", issued_date="5 Dec 2026",
        dashboard_url="https://upstep.test/login", college="GTR",
        marks={"score": 28, "total": 30, "pct": 93.33},
    )
    assert "INTERNSHIP OFFER LETTER" in offer_html
    assert "28/30 (93.3%)" in offer_html
    assert "Shortlisted" in offer_html
    assert "Actions Required" in offer_html
    assert "lily@yopmail.com" not in offer_html

    import io
    from pypdf import PdfReader
    pdf_bytes = mailer.render_offer_letter_pdf(
        company="UpStep", name="Lily Shah", role="Backend Developer (Python)", months=3,
        ref="OFR-00014", issued_date="5 Dec 2026",
        marks={"score": 28, "total": 30, "pct": 93.33},
    )
    assert pdf_bytes.startswith(b"%PDF-")
    text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(pdf_bytes)).pages)
    assert "INTERNSHIP OFFER LETTER" in text
    assert "Lily Shah" in text
    assert "28/30 (93.3%)" in text
    assert "Shortlisted & Selected" in text
    assert "lily@yopmail.com" not in text

    with app.app_context():
        status = mailer.send_mail("lily@yopmail.com", "Congratulations! You passed", "Marks: 28/30\nOpen: https://upstep.test/login")
    assert status == "sent"
    assert calls[0]["text"].startswith("Marks: 28/30")
    assert "html" not in calls[0]
