"""Outgoing messages.
Email: EMAIL_WEBHOOK_URL (e.g. Google Apps Script Web App) when set, otherwise Resend HTTPS API, otherwise SMTP, otherwise only saved in the `outbox` table.
SMS / WhatsApp: saved in `outbox`; also POSTed as JSON {"to","message"} to SMS_WEBHOOK_URL / WHATSAPP_WEBHOOK_URL when set,
so any gateway (MSG91, Twilio, WhatsApp Cloud API wrapper, n8n ...) can be plugged in without code changes."""
import base64
import smtplib
from email.message import EmailMessage

import requests
from flask import current_app

import db


def _log(channel, to, subject, body, status):
    db.run("insert into outbox (to_email, subject, body, status, channel) values (%s,%s,%s,%s,%s)",
           (to, subject[:200], body, status, channel))


def _smtp_send(cfg, to_email, subject, body, attachments=None):
    msg = EmailMessage()
    msg["From"] = cfg.get("SMTP_FROM") or cfg.get("SMTP_USER") or "no-reply@example.com"
    msg["To"], msg["Subject"] = to_email, subject
    msg.set_content(body)
    for name, mime, data in attachments or []:
        maintype, _, subtype = mime.partition("/")
        msg.add_attachment(data, maintype=maintype, subtype=subtype or "octet-stream", filename=name)
    with smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=15) as s:
        s.starttls()
        if cfg.get("SMTP_USER"):
            s.login(cfg["SMTP_USER"], cfg.get("SMTP_PASSWORD", ""))
        s.send_message(msg)


def _encode_attachments(attachments, include_mime=False):
    encoded = []
    for name, mime, data in attachments or []:
        item = {"filename": name, "content": base64.b64encode(data).decode("ascii")}
        if include_mime:
            item["mime"] = mime or "application/octet-stream"
        encoded.append(item)
    return encoded


def email_configured(cfg):
    return bool(cfg.get("EMAIL_WEBHOOK_URL") or cfg.get("RESEND_API_KEY") or cfg.get("SMTP_HOST"))


def _email_webhook_send(cfg, to_email, subject, body, attachments=None):
    payload = {"to": to_email, "subject": subject, "body": body}
    if cfg.get("EMAIL_WEBHOOK_SECRET"):
        payload["secret"] = cfg["EMAIL_WEBHOOK_SECRET"]
    if attachments:
        payload["attachments"] = _encode_attachments(attachments, include_mime=True)
    response = requests.post(cfg["EMAIL_WEBHOOK_URL"], json=payload, timeout=20)
    response.raise_for_status()
    headers = getattr(response, "headers", None) or {}
    if "text/html" in (headers.get("Content-Type") or "").lower():
        raise RuntimeError("Email webhook returned HTML; ensure Apps Script Web App access is set to 'Anyone'.")
    json_fn = getattr(response, "json", None)
    if callable(json_fn):
        try:
            data = json_fn()
        except ValueError:
            data = None
        if isinstance(data, dict) and (data.get("ok") is False or data.get("status") == "error"):
            raise RuntimeError(data.get("error") or data.get("message") or "Email webhook failed.")


def _resend_send(cfg, to_email, subject, body, attachments=None):
    if not cfg.get("RESEND_FROM"):
        raise RuntimeError("RESEND_FROM is required when RESEND_API_KEY is set.")
    payload = {
        "from": cfg["RESEND_FROM"],
        "to": [to_email],
        "subject": subject,
        "text": body,
    }
    if attachments:
        payload["attachments"] = _encode_attachments(attachments)
    response = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {cfg['RESEND_API_KEY']}"},
        json=payload,
        timeout=15,
    )
    response.raise_for_status()


def _deliver_email(cfg, to_email, subject, body, attachments=None):
    if cfg.get("EMAIL_WEBHOOK_URL"):
        _email_webhook_send(cfg, to_email, subject, body, attachments)
    elif cfg.get("RESEND_API_KEY"):
        _resend_send(cfg, to_email, subject, body, attachments)
    elif cfg.get("SMTP_HOST"):
        _smtp_send(cfg, to_email, subject, body, attachments)
    else:
        raise RuntimeError("No email provider is configured.")


def sent_last_24h():
    return db.one("select count(*) as n from outbox where channel='email' and status='sent' and sent_at > now() - interval '24 hours'")["n"]


def send_mail(to_email, subject, body, attachments=None, low=False):
    """attachments: [(filename, mime 'type/subtype', bytes)].
    EMAIL_DAILY_LIMIT (free email plans cap sending, e.g. 100 a day): reminders and digests (low=True) are queued once 80% of the
    budget is used, everything else is sent until the full budget is used; queued mail goes out later (see flush_queue)."""
    cfg = current_app.config
    status, sent_at = "logged", None
    if email_configured(cfg) and to_email:
        limit = int(cfg.get("EMAIL_DAILY_LIMIT") or 0)
        used = sent_last_24h() if limit else 0
        if limit and (used >= limit or (low and used >= int(limit * 0.8))):
            status = "queued"
        else:
            try:
                _deliver_email(cfg, to_email, subject, body, attachments)
                status, sent_at = "sent", True
            except Exception:
                current_app.logger.exception("Email send failed")
                status = "failed"
    db.run("insert into outbox (to_email, subject, body, status, channel, sent_at) values (%s,%s,%s,%s,'email', case when %s then now() end)",
           (to_email or "", subject[:200], body, status, bool(sent_at)))
    return status


def flush_queue(max_items=50):
    """Send queued emails, oldest first, while the daily budget (minus 20% headroom for important mail) allows."""
    cfg = current_app.config
    limit = int(cfg.get("EMAIL_DAILY_LIMIT") or 0)
    if not email_configured(cfg):
        return 0
    sent = 0
    for row in db.q("select id, to_email, subject, body from outbox where status='queued' and channel='email' order by id limit %s", (max_items,)):
        if limit and sent_last_24h() >= int(limit * 0.8):
            break
        try:
            _deliver_email(cfg, row["to_email"], row["subject"], row["body"])
            db.run("update outbox set status='sent', sent_at=now() where id=%s", (row["id"],))
            sent += 1
        except Exception:
            current_app.logger.exception("Email send failed for queued mail %s", row["id"])
            db.run("update outbox set status='failed' where id=%s", (row["id"],))
    return sent


def _webhook(channel, to, body):
    url = current_app.config.get(f"{channel.upper()}_WEBHOOK_URL")
    if not url:
        return "logged"
    try:
        r = requests.post(url, json={"to": to, "message": body}, timeout=10)
        return "sent" if r.status_code < 300 else "failed"
    except Exception:
        current_app.logger.exception("%s webhook failed", channel)
        return "failed"


def send_sms(phone, body):
    status = _webhook("sms", phone, body)
    _log("sms", phone, "SMS", body, status)
    return status


def send_whatsapp(phone, body):
    status = _webhook("whatsapp", phone, body)
    _log("whatsapp", phone, "WhatsApp", body, status)
    return status
