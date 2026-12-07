from flask import Blueprint, current_app, jsonify, request

import ai
import automation
import db
import mailer
import services
import storage
from core import site_settings
from security import EMAIL_RE, _load_user, allow, bad, check_password_hash, client_ip, generate_password_hash, make_token, password_problem, text

bp = Blueprint("public", __name__, url_prefix="/api")

PUBLIC_KEYS = ("company_name", "tagline", "contact_email", "adsense_client", "adsense_slot", "enrolment_fee_inr")


@bp.get("/public/info")
def info():
    s = site_settings()
    role_rows = db.q("select title, track, requires_test from open_roles where active order by track, title")
    roles = [r["title"] for r in role_rows]
    import gateway
    pay_ok = gateway.mode() == "razorpay" or not current_app.config.get("PRODUCTION")      # false = no way to take real money yet
    return jsonify(settings={k: s.get(k, "") for k in PUBLIC_KEYS}, roles=roles, role_tracks=role_rows, payments_enabled=pay_ok)


@bp.post("/applications")
def apply():
    f = request.form
    if f.get("website"):                      # honeypot: real people never fill this hidden field
        return jsonify(message="Application received."), 201
    if not allow(f"apply:{client_ip()}", 5, 3600):
        bad("Too many applications from this connection. Please try again later.", 429)

    signed_in = _load_user()
    body = {k: f.get(k, "") for k in ("name", "email", "phone", "college", "role", "message")}
    if signed_in:
        body["name"] = body["name"] or signed_in["name"] or ""
        body["email"] = signed_in["email"] or ""
        body["phone"] = body["phone"] or signed_in.get("phone") or ""
        body["college"] = body["college"] or signed_in.get("college") or "Student"
    name = text(body, "name", 120, True, "Full name")
    email = text(body, "email", 160, True, "Email").lower()
    phone = text(body, "phone", 20, True, "Phone number")
    college = text(body, "college", 200, True, "College name")
    role = text(body, "role", 120, True, "Role")
    message = text(body, "message", 1500)
    if len(name) < 2:
        bad("Please enter your full name.")
    if not EMAIL_RE.match(email):
        bad("Please enter a valid email address.")
    digits = "".join(c for c in phone if c.isdigit())
    if not 8 <= len(digits) <= 15:
        bad("Please enter a valid phone number.")
    role_row = db.one("select requires_test from open_roles where title=%s and active", (role,))
    if not role_row:
        bad("Please choose one of the listed roles.")
    raw_timeline = (f.get("timeline_months") or "").strip()
    try:
        timeline = int(raw_timeline) if raw_timeline else None
    except ValueError:
        timeline = 0
    if timeline not in (1, 3, 4, 6) and (timeline is not None or role_row["requires_test"]):
        bad("Please choose how long you want the internship to be: 1, 3, 4 or 6 months.")
    password = f.get("password") or ""
    account = signed_in
    if role_row["requires_test"] and not signed_in:                    # these roles run on a login dashboard
        problem = password_problem(password)
        if problem:
            bad(problem)
        account = db.one("select * from users where lower(email)=%s", (email,))
        if account and not check_password_hash(account["password_hash"], password):
            bad("This email already has an account. Enter that account's password, or use Forgot password on the sign-in page.", 409)
    if db.one("select 1 from applications where lower(email)=%s and role_applied=%s", (email, role)):
        bad("You have already applied for this role with this email. We will contact you if you are shortlisted.", 409)
    if f.get("accept_terms") not in ("1", "true", "on", "yes"):
        bad("Please tick the box to accept the Terms of Use, Privacy Policy and Internship Terms.")
    file = request.files.get("resume")
    if file and file.filename:
        try:
            ext, data = storage.validate_resume(file)
        except ValueError as e:
            bad(str(e))
        try:
            key = storage.save_resume(ext, data)
        except Exception:
            current_app.logger.exception("resume upload failed")
            bad("We could not save your resume right now. Please try again in a minute.", 502)
        resume_name = (file.filename or "resume")[:160]
    elif signed_in and signed_in.get("resume_path"):
        key = signed_in["resume_path"]
        resume_name = (signed_in.get("resume_name") or "resume.pdf")[:160]
    else:
        bad("Please attach your resume.")

    row = db.one("""insert into applications (name,email,phone,college,role_applied,message,resume_path,resume_name,timeline_months,mcq_stage)
                     values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) returning *""",
                 (name, email, phone, college, role, message, key, resume_name, timeline,
                  "test_open" if role_row["requires_test"] else None))
    user_payload = None
    if role_row["requires_test"]:
        if not account:
            account = db.one("""insert into users (name,email,phone,password_hash,role,college,email_verified) values (%s,%s,%s,%s,'applicant',%s,true) returning *""",
                             (name, email, phone, generate_password_hash(password), college))
        db.run("update applications set applicant_user_id=%s where id=%s", (account["id"], row["id"]))
        from routes.auth_routes import me_payload
        user_payload = {"token": make_token(account), "user": me_payload(account)}
    services.record_consent(("terms", "privacy", "internship-terms"), "apply", user_payload and account["id"], email, client_ip())
    try:
        ai.screen_application(row["id"])              # sorts the admin list by skill match; never rejects anyone
    except Exception:
        current_app.logger.exception("resume screening failed")
    company = site_settings().get("company_name", "our team")
    link = automation.status_link(row["id"])
    try:
        services.notify_admins_application(row, "Not given yet" if role_row["requires_test"] else "Not required for this role")
    except Exception:
        current_app.logger.exception("admin apply notification failed")
    if role_row["requires_test"]:                    # software-engineer track: sign in at /login to view and start the test on /me
        mailer.send_mail(email, f"Your {company} application and test link",
                         f"Hi {name},\n\nThank you for applying for {role} ({timeline}-month internship) at {company}.\n\n"
                         f"Sign in with this email to view your dashboard and start your online test: {services.site_url()}/login\n\n- 30 multiple-choice questions, 30 seconds each\n- Pass mark: 21 out of 30\n"
                         f"- 2 attempts per day (if you do not qualify, you can retake the test after 24 hours)\n- Pass, and our team will review your score for shortlisting\n\nGood luck!\n\n– {company}")
        return jsonify(message="We have received your application. Open your dashboard to take the online test.", status_url="/me", **(user_payload or {})), 201
    sent_test = services.automation_on() and automation.send_test_invite(row)
    if not sent_test:
        mailer.send_mail(email, f"We received your application – {company}",
                         f"Hi {name},\n\nThank you for applying for {role} at {company}. We have received your application.\n"
                         f"Track your application any time: {link}\nIf you are shortlisted, we will get back to you on this email address.\n\n– {company}")
    return jsonify(message=("We have received your application and emailed you a link to take the short online test." if sent_test
                            else "We have received your application. If you are shortlisted, we will get back to you by email."),
                   status_url=f"/status/{row['access_token'] or link.rsplit('/', 1)[-1]}"), 201
