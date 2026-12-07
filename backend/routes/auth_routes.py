from datetime import datetime, timedelta, timezone

from flask import Blueprint, current_app, g, jsonify, request

import db
import mailer
import services
from security import (EMAIL_RE, allow, auth, bad, check_password_hash, client_ip, generate_password_hash, hash_token, make_token, new_token,
                      password_problem, text)

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def me_payload(u):
    out = {"id": u["id"], "name": u["name"], "email": u["email"], "role": u["role"],
           "must_change_password": u["must_change_password"], "email_verified": u["email_verified"],
           "track": u.get("track"), "phone": u.get("phone"),
           "has_resume": bool(u.get("resume_path")), "resume_name": u.get("resume_name")}
    if u["role"] == "student" and u["mentor_id"]:
        m = db.one("select name from users where id=%s", (u["mentor_id"],))
        out["mentor_name"] = m["name"] if m else None
    return out


def _maybe_promote_intern(u):
    if not u or u.get("role") != "applicant":
        return u
    app_row = db.one(
        """select id from applications
           where (applicant_user_id=%s or user_id=%s or lower(email)=%s)
             and mcq_stage in ('training','working','submitted','completed')
           order by id desc limit 1""",
        (u["id"], u["id"], (u.get("email") or "").lower()),
    )
    if not app_row:
        return u
    try:
        services.ensure_student_enrolled_for_intern(app_row["id"], how="accepted offer")
        return db.one("select * from users where id=%s", (u["id"],)) or u
    except Exception:
        return u


@bp.post("/login")
def login():
    body = request.get_json(silent=True) or {}
    email = (body.get("email") or "").strip().lower()
    pw = body.get("password") or ""
    if not allow(f"login:{client_ip()}:{email}", 8, 300):
        bad("Too many attempts. Please wait a few minutes and try again.", 429)
    u = db.one("select * from users where lower(email)=%s", (email,))
    if not u or not u["is_active"] or not check_password_hash(u["password_hash"], pw):
        bad("Email or password is incorrect.", 401)
    u = _maybe_promote_intern(u)
    return jsonify(token=make_token(u), user=me_payload(u))


@bp.get("/me")
@auth()
def me():
    u = _maybe_promote_intern(g.user)
    return jsonify(user=me_payload(u))


@bp.post("/change-password")
@auth()
def change_password():
    body = request.get_json(silent=True) or {}
    if not check_password_hash(g.user["password_hash"], body.get("current") or ""):
        bad("Current password is incorrect.", 400)
    new = body.get("new") or ""
    problem = password_problem(new)
    if problem:
        bad(problem)
    if new == body.get("current"):
        bad("Choose a password different from the current one.")
    db.run("update users set password_hash=%s, must_change_password=false where id=%s",
           (generate_password_hash(new), g.user["id"]))
    return jsonify(ok=True)


# ---------------------------------------------------------------- directory members (public sign-up)
def _issue_token(user_id, kind, hours):
    raw = new_token()
    db.run("insert into auth_tokens (user_id, kind, token_hash, expires_at) values (%s,%s,%s,%s)",
           (user_id, kind, hash_token(raw), datetime.now(timezone.utc) + timedelta(hours=hours)))
    return raw


def _send_verification(u):
    raw = _issue_token(u["id"], "verify", 48)
    co = services.company()
    mailer.send_mail(u["email"], f"Confirm your email – {co}",
                     f"Hi {u['name']},\n\nPlease confirm your email address so you can post reviews:\n"
                     f"{services.site_url()}/verify-email/{raw}\n\nThis link works for 48 hours.\n\n– {co}")


import secrets
import storage


@bp.post("/send-otp")
def send_register_otp():
    """Send a 6-digit email verification OTP to a new student before completing registration."""
    b = request.get_json(silent=True) or {}
    if not allow(f"otp:{client_ip()}", 8, 3600):
        bad("Too many OTP requests from this connection. Please try again later.", 429)
    name = text(b, "name", 120, True, "Full name")
    email = text(b, "email", 160, True, "Email").lower()
    if len(name) < 2:
        bad("Please enter your full name.")
    if not EMAIL_RE.match(email):
        bad("Please enter a valid email address.")
    if db.one("select 1 from users where lower(email)=%s", (email,)):
        bad("This email is already registered. Please sign in instead.", 409)
    otp = f"{secrets.randbelow(900000) + 100000}"
    db.run(
        """insert into email_otps (email, code_hash, expires_at)
           values (%s, %s, now() + interval '10 minutes')
           on conflict (email) do update set code_hash=excluded.code_hash, expires_at=excluded.expires_at, created_at=now()""",
        (email, hash_token(otp)),
    )
    co = services.company()
    mail_status = mailer.send_mail(
        email,
        f"Your {co} verification OTP: {otp}",
        f"Hi {name},\n\nYour {co} email verification code is: {otp}\n\nThis code is valid for 10 minutes.\n\n– {co}",
    )
    if mail_status == "failed":
        bad("Could not deliver verification OTP email. Check the email address and try again.", 502)
    out = {"ok": True, "message": "Verification OTP sent to your email."}
    if current_app.config.get("DEV_SHOW_OTP"):
        out["dev_otp"] = otp
    return jsonify(out)


@bp.post("/register-student")
def register_student():
    """Verify email OTP, store resume + category (cs/commerce) + phone, and sign the student in."""
    f = request.form
    if not allow(f"regstu:{client_ip()}", 8, 3600):
        bad("Too many sign-ups from this connection. Please try again later.", 429)
    body = {k: f.get(k, "") for k in ("name", "email", "phone", "otp", "category")}
    name = text(body, "name", 120, True, "Full name")
    email = text(body, "email", 160, True, "Email").lower()
    phone = text(body, "phone", 20, True, "Contact number")
    otp = (body.get("otp") or "").strip()
    raw_cat = (body.get("category") or "cs").strip().lower()
    track = "commerce" if raw_cat == "commerce" else "cs"
    pw = f.get("password") or ""
    if len(name) < 2:
        bad("Please enter your full name.")
    if not EMAIL_RE.match(email):
        bad("Please enter a valid email address.")
    digits = "".join(c for c in phone if c.isdigit())
    if not 8 <= len(digits) <= 15:
        bad("Please enter a valid contact number.")
    if len(otp) != 6 or not otp.isdigit():
        bad("Enter the 6-digit OTP sent to your email.")
    problem = password_problem(pw)
    if problem:
        bad(problem)
    if f.get("accept_terms") not in ("1", "true", "on", "yes"):
        bad("Please accept the Terms of Use, Privacy Policy and Internship Terms.")
    if db.one("select 1 from users where lower(email)=%s", (email,)):
        bad("This email is already registered. Please sign in instead.", 409)

    otp_row = db.one("select * from email_otps where email=%s", (email,))
    if not otp_row or otp_row["expires_at"] < datetime.now(timezone.utc) or otp_row["code_hash"] != hash_token(otp):
        bad("Invalid or expired OTP. Please request a new code.", 400)

    file = request.files.get("resume")
    if not file or not file.filename:
        bad("Please attach your resume (PDF or Word).")
    try:
        ext, data = storage.validate_resume(file)
    except ValueError as e:
        bad(str(e))
    try:
        key = storage.save_resume(ext, data)
    except Exception:
        current_app.logger.exception("register resume upload failed")
        bad("We could not save your resume right now. Please try again in a minute.", 502)

    u = db.one(
        """insert into users (name,email,phone,password_hash,role,email_verified,track,resume_path,resume_name)
           values (%s,%s,%s,%s,'applicant',true,%s,%s,%s) returning *""",
        (name, email, phone, generate_password_hash(pw), track, key, (file.filename or "resume")[:160]),
    )
    db.run("delete from email_otps where email=%s", (email,))
    services.record_consent(("terms", "privacy", "internship-terms"), "register", u["id"], email, client_ip())
    try:
        services.notify_admins_registration(u)
    except Exception:
        current_app.logger.exception("admin registration notification failed")
    return jsonify(token=make_token(u), user=me_payload(u), message="Registration complete!"), 201


@bp.post("/register")
def register():
    """Anyone can create a free account to review classes. These accounts cannot see any internship data."""
    b = request.get_json(silent=True) or {}
    if not allow(f"register:{client_ip()}", 5, 3600):
        bad("Too many sign-ups from this connection. Please try again later.", 429)
    name = text(b, "name", 80, True, "Name")
    email = text(b, "email", 160, True, "Email").lower()
    pw = b.get("password") or ""
    if len(name) < 2:
        bad("Please enter your name.")
    if not EMAIL_RE.match(email):
        bad("Please enter a valid email address.")
    problem = password_problem(pw)
    if problem:
        bad(problem)
    if not b.get("accept_terms"):
        bad("Please accept the Terms of Use and Privacy Policy to continue.")
    if db.one("select 1 from users where lower(email)=%s", (email,)):
        bad("An account with this email already exists. Try signing in or resetting your password.", 409)
    u = db.one("""insert into users (name,email,password_hash,role,email_verified) values (%s,%s,%s,'member',false) returning *""",
               (name, email, generate_password_hash(pw)))
    services.record_consent(("terms", "privacy"), "register", u["id"], email, client_ip())
    _send_verification(u)
    return jsonify(token=make_token(u), user=me_payload(u),
                   message="Account created. We emailed you a link to confirm your address."), 201


@bp.post("/verify-email")
def verify_email():
    raw = (request.get_json(silent=True) or {}).get("token") or ""
    row = db.one("select * from auth_tokens where token_hash=%s and kind='verify'", (hash_token(raw),))
    if not row or row["used_at"] or row["expires_at"] < datetime.now(timezone.utc):
        bad("This confirmation link is invalid or has expired. Request a new one from your account.", 400)
    with db.tx() as t:
        t.run("update auth_tokens set used_at=now() where id=%s", (row["id"],))
        t.run("update users set email_verified=true where id=%s", (row["user_id"],))
    return jsonify(ok=True)


@bp.post("/resend-verification")
@auth()
def resend_verification():
    if g.user["email_verified"]:
        return jsonify(ok=True, message="Your email is already confirmed.")
    if not allow(f"resend:{g.user['id']}", 3, 3600):
        bad("Please wait before requesting another email.", 429)
    _send_verification(g.user)
    return jsonify(ok=True, message="We sent you a new confirmation link.")


# ---------------------------------------------------------------- password reset by email link
@bp.post("/forgot-password")
def forgot_password():
    """Always answers the same way, so nobody can use this to find out who has an account."""
    b = request.get_json(silent=True) or {}
    email = (b.get("email") or "").strip().lower()
    if not allow(f"forgot:{client_ip()}", 5, 3600):
        bad("Too many requests. Please try again later.", 429)
    u = db.one("select * from users where lower(email)=%s and is_active", (email,)) if EMAIL_RE.match(email) else None
    if u and allow(f"forgot-user:{u['id']}", 3, 3600):
        raw = _issue_token(u["id"], "reset", 1)
        co = services.company()
        mailer.send_mail(u["email"], f"Reset your password – {co}",
                         f"Hi {u['name']},\n\nSomeone asked to reset the password for this account. If it was you, open:\n"
                         f"{services.site_url()}/reset-password/{raw}\n\nThe link works once and expires in 1 hour. "
                         f"If it was not you, ignore this email: your password has not changed.\n\n– {co}")
    return jsonify(ok=True, message="If an account exists for that email, we have sent a reset link.")


@bp.post("/reset-password")
def reset_password():
    b = request.get_json(silent=True) or {}
    raw, new = b.get("token") or "", b.get("password") or ""
    row = db.one("select * from auth_tokens where token_hash=%s and kind='reset'", (hash_token(raw),))
    if not row or row["used_at"] or row["expires_at"] < datetime.now(timezone.utc):
        bad("This reset link is invalid or has expired. Please request a new one.", 400)
    problem = password_problem(new)
    if problem:
        bad(problem)
    with db.tx() as t:
        t.run("update auth_tokens set used_at=now() where id=%s", (row["id"],))
        t.run("update auth_tokens set used_at=now() where user_id=%s and kind='reset' and used_at is null", (row["user_id"],))
        t.run("update users set password_hash=%s, must_change_password=false where id=%s", (generate_password_hash(new), row["user_id"]))
    return jsonify(ok=True)
