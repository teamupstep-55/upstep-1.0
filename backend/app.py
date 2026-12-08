import os
import secrets
from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

import click
from dotenv import load_dotenv
from flask import Flask, jsonify
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS
from werkzeug.security import generate_password_hash

import alerts
import db
from security import ApiError, password_problem

import seo
load_dotenv()
HERE = os.path.dirname(os.path.abspath(__file__))


_PING_STARTED = False


class Provider(DefaultJSONProvider):
    @staticmethod
    def default(o):
        if isinstance(o, (datetime, date)):
            return o.isoformat()
        if isinstance(o, time):
            return o.isoformat(timespec="minutes")          # interview times: "10:30"
        if isinstance(o, Decimal):
            return float(o)
        return DefaultJSONProvider.default(o)


def ensure_schema(app):
    """Self-heal an out-of-date database. The apply form needs open_roles.track/requires_test and the intern-flow columns; if the
    SQL migrations were never run on the live database, /api/public/info fails and the form shows no roles. This checks once at
    startup and, only if something is missing, runs the (idempotent) migration files. Set AUTO_MIGRATE=0 to switch it off."""
    try:
        db.one("select track, requires_test from open_roles limit 1")
        db.one("select timeline_months, mcq_stage, applicant_user_id, completed_at, project_repo_url, mentor_id from applications limit 1")
        db.one("select application_id from intern_daily_logs limit 1")
        db.one("select application_id from intern_weekly_updates limit 1")
        db.one("select id from remote_jobs limit 1")
        db.one("select track, resume_path, resume_name from users limit 1")
        db.one("select email from email_otps limit 1")
        if (db.one("select count(*) c from mcq_questions")["c"] == 0
                or db.one("select count(*) c from mcq_questions where topic='python_basics'")["c"] < 60
                or db.one("select count(*) c from mcq_questions where topic='fullstack'")["c"] < 40):
            import mcq_bank
            mcq_bank.seed()
        return
    except Exception as e:                                      # noqa: BLE001
        app.logger.warning("Database schema is behind (%s). Applying migrations.", e)
    for name in ("migration_intern_test.sql", "migration_intern_login.sql", "migration_intern_flow.sql", "migration_intern_dashboard.sql", "migration_jobs_and_cleanup.sql", "migration_student_register_otp.sql"):
        try:
            db.apply_sql_file(os.path.join(HERE, "..", "supabase", name))
            app.logger.info("Applied %s", name)
        except Exception:                                       # noqa: BLE001
            app.logger.exception("Could not apply %s: run it by hand in the Supabase SQL editor.", name)


def create_app(test_config=None):
    app = Flask(__name__)
    app.json = Provider(app)
    env = os.environ.get
    secret = env("SECRET_KEY")
    if not secret:
        if env("PRODUCTION") == "1":
            raise RuntimeError("Set SECRET_KEY in the environment for production.")
        secret = secrets.token_hex(32)  # dev only: sessions reset on every restart
    app.config.update(
        SECRET_KEY=secret,
        DATABASE_URL=env("DATABASE_URL", ""),
        TZ=ZoneInfo(env("APP_TIMEZONE", "Asia/Kolkata")),
        TOKEN_HOURS=int(env("TOKEN_HOURS", "12")),
        MAX_CONTENT_LENGTH=4 * 1024 * 1024,
        SUPABASE_URL=env("SUPABASE_URL", ""),
        SUPABASE_SERVICE_KEY=env("SUPABASE_SERVICE_KEY", ""),
        SUPABASE_BUCKET=env("SUPABASE_BUCKET", "resumes"),
        LOCAL_UPLOAD_DIR=os.path.join(HERE, "uploads"),
        RESEND_API_KEY=env("RESEND_API_KEY", ""),
        RESEND_FROM=env("RESEND_FROM", ""),
        EMAIL_WEBHOOK_URL=env("EMAIL_WEBHOOK_URL", ""),
        EMAIL_WEBHOOK_SECRET=env("EMAIL_WEBHOOK_SECRET", ""),
        SMTP_HOST=env("SMTP_HOST", ""), SMTP_PORT=int(env("SMTP_PORT", "587")),
        SMTP_USER=env("SMTP_USER", ""), SMTP_PASSWORD=env("SMTP_PASSWORD", ""), SMTP_FROM=env("SMTP_FROM", ""),
        SITE_URL=env("SITE_URL") or env("RENDER_EXTERNAL_URL") or "https://upstep-1-0.onrender.com",
        RENDER_EXTERNAL_URL=env("RENDER_EXTERNAL_URL", ""),
        TESTING_NO_LIMITS=env("DISABLE_RATE_LIMITS") == "1",   # for automated tests only
        PRODUCTION=env("PRODUCTION") == "1",
        TRUST_PROXY=env("TRUST_PROXY") == "1",                 # only behind a proxy you control (Render, Nginx ...)
        FRONTEND_DIST=env("FRONTEND_DIST", os.path.join(HERE, "..", "frontend", "dist")),
        RAZORPAY_KEY_ID=env("RAZORPAY_KEY_ID", ""), RAZORPAY_KEY_SECRET=env("RAZORPAY_KEY_SECRET", ""),
        RAZORPAY_WEBHOOK_SECRET=env("RAZORPAY_WEBHOOK_SECRET", ""),
        ANTHROPIC_API_KEY=env("ANTHROPIC_API_KEY", ""), ANTHROPIC_MODEL=env("ANTHROPIC_MODEL", "claude-sonnet-5-5"),
        SMS_WEBHOOK_URL=env("SMS_WEBHOOK_URL", ""), WHATSAPP_WEBHOOK_URL=env("WHATSAPP_WEBHOOK_URL", ""),
        ALERT_WEBHOOK_URL=env("ALERT_WEBHOOK_URL", ""),
        DEV_SHOW_OTP=env("DEV_SHOW_OTP") == "1",               # development only: shows OTP codes on screen
        AUTO_SCHEDULER=env("AUTO_SCHEDULER") == "1",
        REDIS=None,
        CRON_SECRET=env("CRON_SECRET", ""),                    # lets an outside scheduler wake the app and run the automations
        EMAIL_DAILY_LIMIT=int(env("EMAIL_DAILY_LIMIT", "0") or 0),   # e.g. 100 on a free email plan; 0 = no limit
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["DATABASE_URL"]:
        raise RuntimeError("DATABASE_URL is empty. Copy .env.example to .env and paste your Supabase connection string.")
    db.init_pool(app.config["DATABASE_URL"], int(env("DB_POOL_MAX", "5")))
    if not test_config and env("AUTO_MIGRATE", "1") != "0":
        ensure_schema(app)

    if env("REDIS_URL"):
        try:
            import redis
            r = redis.Redis.from_url(env("REDIS_URL"), socket_timeout=2, decode_responses=True)
            r.ping()
            app.config["REDIS"] = r
        except Exception as e:                                  # noqa: BLE001
            app.logger.warning("REDIS_URL set but Redis is not reachable (%s): using in-memory rate limits", e)
    alerts.init_sentry(env("SENTRY_DSN"))
    if app.config["PRODUCTION"] and not app.config.get("SUPABASE_URL"):
        app.logger.error("PRODUCTION=1 but Supabase Storage is not configured: uploaded resumes would be saved on the server's disk, "
                         "which most free hosts wipe on every restart. Set SUPABASE_URL and SUPABASE_SERVICE_KEY.")

    origins = [o.strip() for o in env("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
    CORS(app, resources={r"/api/*": {"origins": origins}}, allow_headers=["Authorization", "Content-Type"])

    from routes import (ads, applicant, auth_routes, automation_routes, certs, chat, classes, classes_admin, common, courses, cron, intern_admin, jobs, legal, mcq,
                        payments, public, resume, staff, student)
    for mod in (auth_routes, public, student, staff, chat, common, legal, classes, classes_admin, courses, applicant, mcq, intern_admin, jobs, resume, payments, certs, ads, automation_routes, cron):
        app.register_blueprint(mod.bp)
    from routes import notify
    app.register_blueprint(notify.bp)
    import seo
    app.register_blueprint(seo.bp)                              # last: its catch-all serves the React app

    @app.errorhandler(ApiError)
    def api_error(e):
        return jsonify(error=e.message), e.status

    @app.errorhandler(404)
    def nf(_):
        return jsonify(error="Not found."), 404

    @app.errorhandler(413)
    def too_big(_):
        return jsonify(error="That upload is too large (limit 3 MB)."), 413

    @app.errorhandler(405)
    def na(_):
        return jsonify(error="Method not allowed."), 405

    @app.errorhandler(Exception)
    def boom(e):
        app.logger.exception(e)
        alerts.notify(f"500 error: {type(e).__name__}: {e}")
        return jsonify(error="Something went wrong on our side. Please try again."), 500

    @app.after_request
    def headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Cache-Control", "no-store")
        return resp

    @app.get("/api/health")
    def health():
        """Point an uptime monitor (UptimeRobot, Better Stack ...) at this URL."""
        db.one("select 1 as ok")
        return jsonify(ok=True)

    # ---------------- CLI
    @app.cli.command("init-db")
    def init_db_cmd():
        """Create all tables (same as running supabase/schema.sql)."""
        db.apply_sql_file(os.path.join(HERE, "..", "supabase", "schema.sql"))
        import seed_data
        seed_data.ensure_defaults()
        import mcq_bank
        click.echo(f"Database ready. {mcq_bank.seed()} test questions added.")

    @app.cli.command("seed-mcq")
    def seed_mcq_cmd():
        """Add any new questions from mcq_bank.py to the internship test (existing ones are kept)."""
        import mcq_bank
        click.echo(f"{mcq_bank.seed()} questions added.")

    @app.cli.command("run-automations")
    @click.option("--force", is_flag=True, help="Also send the weekly report and stand-up digests now.")
    def run_automations_cmd(force):
        """Run every scheduled job once (reminders, task unlock, certificates ...). Put this in cron, e.g. every 30 minutes."""
        import automation
        for k, v in automation.run_all(force=force).items():
            click.echo(f"{k}: {v}")

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.option("--name", prompt=True)
    @click.password_option()
    def create_admin_cmd(email, name, password):
        """Create (or reset) an admin account."""
        email = email.strip().lower()
        problem = password_problem(password)
        if problem:
            raise click.ClickException(problem)
        db.run("""insert into users (name,email,password_hash,role) values (%s,%s,%s,'admin')
                  on conflict (lower(email)) do update set role='admin', password_hash=excluded.password_hash, is_active=true""",
               (name.strip(), email, generate_password_hash(password)))
        click.echo(f"Admin ready: {email}")

    @app.cli.command("demo-data")
    def demo_cmd():
        """Add a demo mentor, 6 students, tasks, classes and a standup (password for all: Demo@1234)."""
        from demo import load
        click.echo(load())

    if app.config["AUTO_SCHEDULER"] and not app.config.get("TESTING"):
        import automation
        automation.start_scheduler(app, int(env("AUTO_INTERVAL_MIN", "30")))

    # ---- keep-awake: Render free plan sleeps after 15 idle minutes ----
    ping_url = os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/")
    global _PING_STARTED
    if (not test_config and ping_url
            and os.environ.get("SELF_PING", "1") != "0"
            and not _PING_STARTED):
        _PING_STARTED = True
        import threading
        import time as _time
        import urllib.request

        def _self_ping():
            _time.sleep(120)
            while True:
                try:
                    urllib.request.urlopen(ping_url + "/api/health", timeout=30).read()
                except Exception as e:
                    app.logger.warning("self-ping failed: %s", e)
                _time.sleep(600)

        threading.Thread(target=_self_ping, daemon=True, name="self-ping").start()

    return app


app = None
if os.environ.get("DATABASE_URL"):
    app = create_app()

if __name__ == "__main__":
    (app or create_app()).run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")),
                             debug=os.environ.get("FLASK_DEBUG") == "1")