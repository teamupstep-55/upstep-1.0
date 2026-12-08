"""Outgoing messages.
Email: EMAIL_WEBHOOK_URL (e.g. Google Apps Script Web App) when set, otherwise Resend HTTPS API, otherwise SMTP, otherwise only saved in the `outbox` table.
SMS / WhatsApp: saved in `outbox`; also POSTed as JSON {"to","message"} to SMS_WEBHOOK_URL / WHATSAPP_WEBHOOK_URL when set,
so any gateway (MSG91, Twilio, WhatsApp Cloud API wrapper, n8n ...) can be plugged in without code changes."""
import base64
import html as html_lib
import io
import re
import smtplib
from email.message import EmailMessage

import requests
from flask import current_app

import db


def _log(channel, to, subject, body, status):
    db.run("insert into outbox (to_email, subject, body, status, channel) values (%s,%s,%s,%s,%s)",
           (to, subject[:200], body, status, channel))


URL_RE = re.compile(r"(https?://[^\s<>]+)")
KV_RE = re.compile(r"^([A-Za-z][A-Za-z0-9 /&()-]{1,36}):\s+(.+)$")


def _esc(val):
    return html_lib.escape("" if val is None else str(val))


def _linkify(text):
    escaped = _esc(text)
    return URL_RE.sub(lambda m: f'<a href="{m.group(1)}" style="color:#1d4ed8;text-decoration:underline;word-break:break-all;">{m.group(1)}</a>', escaped)


def _tone_for_subject(subject):
    s = (subject or "").lower()
    if any(k in s for k in ("congrat", "shortlisted", "passed", "selected", "welcome", "offer", "onboard")):
        return ("🎉 Congratulations", "#0f766e", "#ecfdf5", True)
    if "interview" in s:
        return ("📅 Interview Update", "#1d4ed8", "#eff6ff", False)
    if any(k in s for k in ("test", "assessment", "application")):
        return ("📝 Application & Assessment", "#174a74", "#eff6ff", False)
    return ("📬 Notification", "#334155", "#f1f5f9", False)


def _format_body_blocks(body):
    lines = (body or "").splitlines()
    blocks = []
    kv_buf = []
    list_buf = []
    first_url = None

    for raw in lines:
        m_url = URL_RE.search(raw)
        if m_url and not first_url:
            first_url = m_url.group(1)

    def flush_kv():
        if not kv_buf:
            return
        rows = "".join(
            f'<tr><td style="padding:6px 10px;color:#475569;font-size:13px;font-weight:600;width:40%;border-bottom:1px solid #e2e8f0;">{_esc(k)}</td>'
            f'<td style="padding:6px 10px;color:#0f172a;font-size:14px;font-weight:700;border-bottom:1px solid #e2e8f0;">{_linkify(v)}</td></tr>'
            for k, v in kv_buf
        )
        blocks.append(f'<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin:14px 0;background:#f8fbff;border:1px solid #dbeafe;border-radius:10px;border-collapse:separate;">{rows}</table>')
        kv_buf.clear()

    def flush_list():
        if not list_buf:
            return
        items = "".join(f'<li style="margin:5px 0;color:#334155;font-size:14px;line-height:1.55;">{_linkify(it)}</li>' for it in list_buf)
        blocks.append(f'<ul style="margin:10px 0 14px;padding-left:20px;">{items}</ul>')
        list_buf.clear()

    for line in lines:
        s = line.strip()
        if not s:
            flush_kv()
            flush_list()
            continue
        if s.startswith("- "):
            flush_kv()
            list_buf.append(s[2:].strip())
            continue
        kv = KV_RE.match(s)
        if kv and not s.lower().startswith(("http:", "https:")):
            flush_list()
            kv_buf.append((kv.group(1), kv.group(2)))
            continue
        flush_kv()
        flush_list()
        if s.startswith(("–", "—")):
            blocks.append(f'<p style="margin:18px 0 0;color:#64748b;font-size:13px;font-weight:600;">{_esc(s)}</p>')
        else:
            blocks.append(f'<p style="margin:0 0 12px;color:#1e293b;font-size:15px;line-height:1.65;">{_linkify(s)}</p>')
    flush_kv()
    flush_list()
    return "".join(blocks), first_url


def _render_card_html(subject, body, company="UpStep"):
    badge_text, badge_fg, badge_bg, celebrate = _tone_for_subject(subject)
    heading = _esc((subject or company).split("–")[0].strip())
    content_html, cta_url = _format_body_blocks(body)
    confetti = (
        '<div style="font-size:13px;letter-spacing:6px;color:#60a5fa;margin-bottom:6px;">✦ &nbsp; ● &nbsp; ◆ &nbsp; ● &nbsp; ✦</div>'
        if celebrate else ""
    )
    cta_html = (
        f'<div style="margin:22px 0 8px;text-align:center;">'
        f'<a href="{_esc(cta_url)}" style="display:inline-block;background:#174a74;color:#ffffff;text-decoration:none;'
        f'font-weight:700;font-size:14px;padding:12px 24px;border-radius:10px;">Open Dashboard →</a></div>'
        if cta_url else ""
    )
    initial = _esc((company or "U")[0].upper())
    return (
        '<!doctype html><html><body style="margin:0;padding:24px 12px;background:#f1f5f9;font-family:Segoe UI,Arial,sans-serif;">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center">'
        '<table role="presentation" width="600" cellspacing="0" cellpadding="0" style="max-width:600px;width:100%;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #e2e8f0;box-shadow:0 8px 24px rgba(15,23,42,.06);">'
        '<tr><td style="height:6px;background:linear-gradient(90deg,#174a74,#2563eb,#3a9bdc);font-size:0;line-height:0;">&nbsp;</td></tr>'
        '<tr><td style="padding:24px 28px 16px;text-align:center;border-bottom:1px solid #f1f5f9;">'
        f'{confetti}'
        f'<div style="display:inline-block;padding:5px 12px;border-radius:999px;background:{badge_bg};color:{badge_fg};font-size:12px;font-weight:700;letter-spacing:.4px;margin-bottom:10px;">{_esc(badge_text)}</div>'
        f'<h1 style="margin:0;color:#174a74;font-size:22px;line-height:1.3;">{heading}</h1>'
        f'<p style="margin:6px 0 0;color:#64748b;font-size:12px;font-weight:600;"><span style="display:inline-block;width:18px;height:18px;line-height:18px;border-radius:99px;background:#174a74;color:#fff;font-size:11px;margin-right:6px;">{initial}</span>{_esc(company)} Internship Portal</p>'
        '</td></tr>'
        f'<tr><td style="padding:24px 28px 20px;">{content_html}{cta_html}</td></tr>'
        f'<tr><td style="padding:14px 28px;background:#f8fafc;border-top:1px solid #e2e8f0;color:#94a3b8;font-size:12px;text-align:center;">Sent by {_esc(company)} · Internship Platform</td></tr>'
        '</table></td></tr></table></body></html>'
    )


def render_offer_letter_html(company, name, role, months, email, ref, issued_date, dashboard_url,
                             college="", marks=None, signatory="", signatory_title="Programme Manager",
                             contact_email="", contact_phone="", contact_address=""):
    """Formal blue-and-white corporate Offer Letter HTML email with marks, shortlist status & email actions required."""
    initial = _esc((company or "U")[0].upper())
    sig_name = _esc(signatory or company)
    dur = f"{months} month{'s' if int(months) > 1 else ''}"
    marks_row = ""
    if marks and marks.get("total"):
        score_str = f"{marks['score']}/{marks['total']} ({marks['pct']:.1f}%)"
        marks_row = f'<li><b>Assessment Score:</b> {_esc(score_str)} (Qualified)</li>'
        marks_sentence = f" Based on your assessment score of <b>{_esc(score_str)}</b>, your application has been officially <b>shortlisted and selected</b>."
    else:
        marks_sentence = " Following review of your application, you have been officially <b>shortlisted and selected</b>."
    contacts = "".join(f'<div>{_esc(x)}</div>' for x in (contact_email, contact_phone, contact_address) if x)
    return (
        '<!doctype html><html><body style="margin:0;padding:24px 12px;background:#eef2f7;font-family:Segoe UI,Arial,sans-serif;">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center">'
        '<table role="presentation" width="640" cellspacing="0" cellpadding="0" style="max-width:640px;width:100%;background:#ffffff;border-radius:12px;overflow:hidden;border:1px solid #cbd5e1;">'
        '<tr><td style="height:10px;background:linear-gradient(90deg,#174a74 68%,#3a9bdc 100%);font-size:0;line-height:0;">&nbsp;</td></tr>'
        '<tr><td style="padding:24px 32px 14px;border-bottom:2px solid #174a74;">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr>'
        f'<td valign="middle"><span style="display:inline-block;width:36px;height:36px;line-height:36px;text-align:center;border-radius:50%;border:2px solid #174a74;color:#174a74;font-weight:800;font-size:18px;margin-right:10px;vertical-align:middle;">{initial}</span>'
        f'<span style="font-size:20px;font-weight:800;color:#174a74;vertical-align:middle;">{_esc(company.upper())}</span></td>'
        f'<td valign="middle" align="right" style="color:#475569;font-size:12px;line-height:1.5;">{contacts}</td>'
        '</tr></table></td></tr>'
        '<tr><td style="padding:22px 32px 8px;text-align:center;">'
        '<h1 style="margin:0;color:#174a74;font-size:22px;letter-spacing:1px;font-weight:800;">INTERNSHIP OFFER LETTER</h1>'
        '</td></tr>'
        '<tr><td style="padding:10px 32px 0;">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="font-size:13px;color:#334155;line-height:1.6;"><tr>'
        f'<td valign="top"><b>To:</b><br><span style="font-size:15px;font-weight:700;color:#0f172a;">{_esc(name)}</span></td>'
        f'<td valign="top" align="right"><b>Date:</b> {_esc(issued_date)}<br><b>Ref:</b> {_esc(ref)}</td>'
        '</tr></table></td></tr>'
        '<tr><td style="padding:18px 32px 10px;color:#1e293b;font-size:14.5px;line-height:1.7;">'
        f'<p style="margin:0 0 12px;"><b>Dear {_esc(name)},</b></p>'
        f'<p style="margin:0 0 14px;">Congratulations! We are pleased to offer you the internship position of <b>{_esc(role)}</b> at <b>{_esc(company)}</b> for <b>{_esc(dur)}</b>.{marks_sentence}</p>'
        '<div style="background:#f8fbff;border:1px solid #dbeafe;border-radius:10px;padding:14px 18px;margin:14px 0;">'
        '<p style="margin:0 0 8px;font-weight:700;color:#174a74;font-size:14px;">Details of the Offer</p>'
        '<ul style="margin:0;padding-left:18px;color:#1e293b;font-size:14px;line-height:1.7;">'
        f'<li><b>Position:</b> {_esc(role)}</li>'
        f'<li><b>Duration:</b> {_esc(dur)} (Training + Real-Time Project)</li>'
        '<li><b>Shortlist Status:</b> Shortlisted &amp; Selected</li>'
        f'{marks_row}'
        f'<li><b>Offer Letter PDF:</b> Attached as Offer-Letter-{_esc(ref)}.pdf</li>'
        '</ul></div>'
        '<div style="background:#fffbeb;border:1px solid #fde68a;border-radius:10px;padding:14px 18px;margin:14px 0;">'
        '<p style="margin:0 0 8px;font-weight:700;color:#92400e;font-size:14px;">Actions Required</p>'
        '<ol style="margin:0;padding-left:18px;color:#78350f;font-size:13.5px;line-height:1.7;">'
        '<li>Download and review your attached Offer Letter PDF.</li>'
        '<li>Sign in to your UpStep dashboard using the button below.</li>'
        '<li>Click <b>Accept &amp; start training</b> to begin your internship journey.</li>'
        '</ol></div>'
        '<p style="margin:12px 0;">We look forward to your contribution and growth with us.</p>'
        f'<div style="margin:20px 0;text-align:center;"><a href="{_esc(dashboard_url)}" style="display:inline-block;background:#174a74;color:#ffffff;text-decoration:none;font-weight:700;font-size:14px;padding:12px 26px;border-radius:10px;">View &amp; Accept Offer Letter →</a></div>'
        '</td></tr>'
        '<tr><td style="padding:6px 32px 24px;text-align:right;color:#1e293b;font-size:13.5px;line-height:1.5;">'
        f'<div>Sincerely,</div><div style="font-size:20px;font-style:italic;color:#174a74;margin:6px 0 2px;">{sig_name}</div>'
        f'<b>{sig_name}</b><br><span style="color:#64748b;font-size:12px;">{_esc(signatory_title)}</span>'
        '</td></tr>'
        '<tr><td style="height:12px;background:linear-gradient(90deg,#174a74 62%,#3a9bdc 100%);font-size:0;line-height:0;">&nbsp;</td></tr>'
        '</table></td></tr></table></body></html>'
    )


def render_offer_letter_pdf(company, name, role, months, ref, issued_date,
                            marks=None, signatory="", signatory_title="Programme Manager",
                            contact_email="", contact_phone="", contact_address=""):
    """Generate a formal A4 blue-and-white Offer Letter PDF (To: shows recipient name only)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfgen import canvas
    from reportlab.platypus import Paragraph

    w, h = A4
    navy = colors.HexColor("#174a74")
    sky = colors.HexColor("#3a9bdc")
    ink = colors.HexColor("#1e293b")
    muted = colors.HexColor("#475569")
    card_bg = colors.HexColor("#f8fbff")
    card_bd = colors.HexColor("#dbeafe")

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"Internship Offer Letter - {name}")

    # Top-right corporate wave ribbon
    p = c.beginPath()
    p.moveTo(w * 0.52, h)
    p.lineTo(w, h)
    p.lineTo(w, h - 68)
    p.curveTo(w * 0.78, h - 72, w * 0.68, h - 34, w * 0.52, h)
    p.close()
    c.setFillColor(navy)
    c.drawPath(p, stroke=0, fill=1)

    p2 = c.beginPath()
    p2.moveTo(w * 0.46, h)
    p2.lineTo(w * 0.52, h)
    p2.curveTo(w * 0.67, h - 34, w * 0.78, h - 74, w, h - 74)
    p2.lineTo(w, h - 82)
    p2.curveTo(w * 0.74, h - 80, w * 0.60, h - 38, w * 0.46, h)
    p2.close()
    c.setFillColor(sky)
    c.drawPath(p2, stroke=0, fill=1)

    # Bottom corporate wave ribbon
    pb = c.beginPath()
    pb.moveTo(0, 0)
    pb.lineTo(w * 0.72, 0)
    pb.curveTo(w * 0.58, 22, w * 0.42, 40, 0, 56)
    pb.close()
    c.setFillColor(navy)
    c.drawPath(pb, stroke=0, fill=1)

    pb2 = c.beginPath()
    pb2.moveTo(0, 56)
    pb2.curveTo(w * 0.42, 40, w * 0.60, 22, w * 0.78, 0)
    pb2.lineTo(w, 0)
    pb2.lineTo(w, 10)
    pb2.curveTo(w * 0.64, 24, w * 0.42, 50, 0, 68)
    pb2.close()
    c.setFillColor(sky)
    c.drawPath(pb2, stroke=0, fill=1)

    # Header: brand emblem + company name on left, contact details below top wave
    m_x = 54
    top_y = h - 92
    c.setStrokeColor(navy)
    c.setLineWidth(2.2)
    c.circle(m_x + 18, top_y + 8, 18, stroke=1, fill=0)
    c.setFillColor(navy)
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(m_x + 18, top_y + 2, (company or "U")[0].upper())
    c.setFont("Helvetica-Bold", 20)
    c.drawString(m_x + 46, top_y + 2, (company or "UpStep").upper())

    c.setFillColor(muted)
    c.setFont("Helvetica", 9.5)
    cy = top_y + 12
    for line in (contact_email, contact_phone, contact_address):
        if line:
            c.drawRightString(w - m_x, cy, str(line))
            cy -= 13

    # Double divider line
    div_y = top_y - 24
    c.setStrokeColor(navy)
    c.setLineWidth(1.5)
    c.line(m_x, div_y, w - m_x, div_y)
    c.setLineWidth(0.5)
    c.line(m_x, div_y - 3, w - m_x, div_y - 3)

    # Title
    c.setFillColor(navy)
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(w / 2, div_y - 38, "INTERNSHIP OFFER LETTER")

    # To (name ONLY) & Date/Ref
    info_y = div_y - 74
    c.setFillColor(ink)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(m_x, info_y, "To:")
    c.setFont("Helvetica-Bold", 12)
    c.drawString(m_x, info_y - 16, str(name))

    c.setFont("Helvetica", 10.5)
    c.drawRightString(w - m_x, info_y, f"Date: {issued_date}")
    c.drawRightString(w - m_x, info_y - 16, f"Ref: {ref}")

    # Body paragraphs
    dur = f"{months} month{'s' if int(months) > 1 else ''}"
    body_style = ParagraphStyle("OfferBody", fontName="Helvetica", fontSize=11, leading=17, textColor=ink)

    def draw_p(text, y_pos):
        para = Paragraph(text, body_style)
        _, ph = para.wrapOn(c, w - 2 * m_x, 300)
        para.drawOn(c, m_x, y_pos - ph)
        return y_pos - ph - 14

    y = info_y - 52
    y = draw_p(f"<b>Dear {_esc(name)},</b>", y)
    if marks and marks.get("total"):
        score_str = f"{marks['score']}/{marks['total']} ({marks['pct']:.1f}%)"
        opening = (
            f"We are pleased to offer you the internship position of <b>{_esc(role)}</b> at "
            f"<b>{_esc(company)}</b> for a duration of <b>{_esc(dur)}</b>. Based on your assessment score of "
            f"<b>{_esc(score_str)}</b>, your application has been officially <b>shortlisted and selected</b>."
        )
    else:
        opening = (
            f"We are pleased to offer you the internship position of <b>{_esc(role)}</b> at "
            f"<b>{_esc(company)}</b> for a duration of <b>{_esc(dur)}</b>. Following review of your application, "
            f"you have been officially <b>shortlisted and selected</b>."
        )
    y = draw_p(opening, y)

    # Details of the Offer box
    items = [
        f"Position: <b>{_esc(role)}</b>",
        f"Duration: <b>{_esc(dur)}</b> (Training & Real-Time Project)",
        "Shortlist Status: <b>Shortlisted &amp; Selected</b>",
    ]
    if marks and marks.get("total"):
        items.append(f"Assessment Score: <b>{marks['score']}/{marks['total']} ({marks['pct']:.1f}%)</b>")
    items.append("Programme Mode: <b>Online Dashboard</b>")

    box_h = 34 + len(items) * 20
    box_y = y - box_h
    c.setFillColor(card_bg)
    c.setStrokeColor(card_bd)
    c.setLineWidth(1)
    c.roundRect(m_x, box_y, w - 2 * m_x, box_h, 8, stroke=1, fill=1)

    c.setFillColor(navy)
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(m_x + 16, box_y + box_h - 22, "Details of the Offer:")

    iy = box_y + box_h - 44
    item_style = ParagraphStyle("OfferItem", fontName="Helvetica", fontSize=10.5, leading=15, textColor=ink)
    for it in items:
        para = Paragraph(f"• &nbsp; {it}", item_style)
        para.wrapOn(c, w - 2 * m_x - 32, 30)
        para.drawOn(c, m_x + 18, iy)
        iy -= 20

    y = box_y - 20
    y = draw_p(
        "We look forward to your valuable contribution and growth with us. Please confirm your acceptance "
        "through your UpStep dashboard.",
        y,
    )

    # Signatory block bottom-right
    sig_name = str(signatory or company)
    sig_y = min(y - 26, 178)
    c.setFillColor(ink)
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(w - m_x, sig_y + 52, "Sincerely,")
    c.setFillColor(navy)
    c.setFont("Times-Italic", 20)
    c.drawRightString(w - m_x, sig_y + 24, sig_name)
    c.setFillColor(ink)
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(w - m_x, sig_y + 6, sig_name)
    c.setFillColor(muted)
    c.setFont("Helvetica", 9.5)
    c.drawRightString(w - m_x, sig_y - 8, str(signatory_title))

    c.showPage()
    c.save()
    return buf.getvalue()


def _smtp_send(cfg, to_email, subject, body, attachments=None, html=None):
    msg = EmailMessage()
    msg["From"] = cfg.get("SMTP_FROM") or cfg.get("SMTP_USER") or "no-reply@example.com"
    msg["To"], msg["Subject"] = to_email, subject
    msg.set_content(body)
    if html:
        msg.add_alternative(html, subtype="html")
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


def _email_webhook_send(cfg, to_email, subject, body, attachments=None, html=None):
    payload = {"to": to_email, "subject": subject, "body": body}
    if html:
        payload["html"] = html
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


def _resend_send(cfg, to_email, subject, body, attachments=None, html=None):
    if not cfg.get("RESEND_FROM"):
        raise RuntimeError("RESEND_FROM is required when RESEND_API_KEY is set.")
    payload = {
        "from": cfg["RESEND_FROM"],
        "to": [to_email],
        "subject": subject,
        "text": body,
    }
    if html:
        payload["html"] = html
    if attachments:
        payload["attachments"] = _encode_attachments(attachments)
    response = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {cfg['RESEND_API_KEY']}"},
        json=payload,
        timeout=15,
    )
    response.raise_for_status()


def _deliver_email(cfg, to_email, subject, body, attachments=None, html=None):
    html_body = html
    if cfg.get("EMAIL_WEBHOOK_URL"):
        _email_webhook_send(cfg, to_email, subject, body, attachments, html=html_body)
    elif cfg.get("RESEND_API_KEY"):
        _resend_send(cfg, to_email, subject, body, attachments, html=html_body)
    elif cfg.get("SMTP_HOST"):
        _smtp_send(cfg, to_email, subject, body, attachments, html=html_body)
    else:
        raise RuntimeError("No email provider is configured.")


def sent_last_24h():
    return db.one("select count(*) as n from outbox where channel='email' and status='sent' and sent_at > now() - interval '24 hours'")["n"]


def send_mail(to_email, subject, body, attachments=None, low=False, html=None):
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
                _deliver_email(cfg, to_email, subject, body, attachments, html=html)
                status, sent_at = "sent", True
            except Exception:
                current_app.logger.exception("Email send failed")
                status = "failed"
    db.run("insert into outbox (to_email, subject, body, status, channel, sent_at) values (%s,%s,%s,%s,'email', case when %s then now() end)",
           (to_email or "", subject[:200], body, status, bool(sent_at)))
    if not low:
        import push
        push.on_mail(to_email, subject, body)        # same alert as a phone notification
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