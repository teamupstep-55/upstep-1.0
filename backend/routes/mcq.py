"""Internship journey on the applicant's dashboard (login at /me, or the private link /status/<token> from older emails):

  apply (creates the login) -> online test for their field (CS or Commerce) (30 questions, 30 s each, pass at 21, 2 attempts per day, then a 24-hour wait)
        -> qualification result -> shortlist / offer letter -> accept = TRAINING (weeks unlock in order)
        -> last week done = REAL-TIME PROJECT (repo for THEIR timeline only) -> submit the link -> admin approves -> COMPLETION CERTIFICATE.

  mcq_stage: test_open | cooldown | passed | offer_sent | training | working | submitted | completed

The clock is kept by the server: a question that is not answered within 30 s (+2 s for network lag) counts as unanswered, even if the
tab is closed or the browser is tampered with. Correct answers are never sent to the browser."""
import calendar
import os
import random
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from flask import Blueprint, current_app, jsonify, request

import db
import mailer
import services
from mcq_bank import TRACK_QUOTAS
from security import _load_user, allow, bad

bp = Blueprint("mcq", __name__, url_prefix="/api/applicant")

TOTAL_QUESTIONS = 30
SECONDS_PER_QUESTION = 30
GRACE_SECONDS = 2
PASS_MARK = 21
MAX_ATTEMPTS = 2
COOLDOWN = timedelta(days=1)                # wait 24 hours after failing 2 attempts before retrying
OFFER_DELAY = timedelta(days=1)             # offer letter arrives the day after passing
GITHUB_RE = re.compile(r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:\.git)?(?:/tree/[\w./-]+)?/?$")
COMMERCE_HOSTS = ("github.com", "drive.google.com", "docs.google.com", "onedrive.live.com", "1drv.ms", "notion.so", "notion.site", "dropbox.com", "canva.com")


def valid_link(track, url):
    """CS interns submit a GitHub repo. Commerce interns submit a GitHub, Google Drive/Docs/Sheets, OneDrive, Notion, Dropbox or Canva link."""
    if len(url) > 300 or not url.startswith("https://") or " " in url:
        return False
    if track == "cs":
        return bool(GITHUB_RE.match(url))
    host = (urlparse(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in COMMERCE_HOSTS)


# Training: weeks unlock one after another. A 1-month internship has the first 2 weeks, every other timeline has all 4.
TRAINING = [
    {"title": "Tools and basics", "text": "Set up your tools, learn the basics and meet your team.",
     "items": ["Set up Git, GitHub and your editor", "Learn the basics for your field", "Meet your mentor and your team"]},
    {"title": "Core skills", "text": "Daily tasks go deeper, with written mentor feedback.",
     "items": ["Do the daily practice tasks", "Read your mentor's feedback", "Build a small practice project"]},
    {"title": "Team practice", "text": "Work in a small group with the same chat and task flow real teams use.",
     "items": ["Join your team's chat and stand-up", "Split a task and finish it together", "Show a short demo"]},
    {"title": "Interviews and resume", "text": "Mock interviews, resume sessions and your move to the real project.",
     "items": ["Take a mock interview", "Fix your resume with feedback", "Read your project brief"]},
]


def training_weeks(months):
    return TRAINING[:2] if months == 1 else TRAINING


def dashboard_url():
    return f"{services.site_url()}/login"


def _now():
    return datetime.now(timezone.utc)


def _fmt(dt):
    return dt.astimezone(current_app.config["TZ"]).strftime("%d %b %Y, %I:%M %p")


def _load(token=None):
    """The application for this request: by private link (token) or, with no token, the signed-in applicant's own application."""
    base = """select a.*, r.track, r.requires_test from applications a left join open_roles r on r.title=a.role_applied"""
    if token is None:
        u = _load_user()
        if not u:
            bad("Please sign in again.", 401)
        if not allow(f"mcq-u:{u['id']}", 900, 3600):
            bad("Too many requests. Please wait a minute.", 429)
        a = db.one(base + " where (a.applicant_user_id=%s or a.user_id=%s) order by a.id desc limit 1", (u["id"], u["id"]))
        if not a:
            bad("We could not find an application for this account. Apply first.", 404)
        return a
    if not allow(f"mcq:{(token or '-')[:12]}", 900, 3600):      # per applicant, so a whole college behind one IP is not blocked
        bad("Too many requests. Please wait a minute.", 429)
    a = db.one(base + " where a.access_token=%s", (token or "-",))
    if not a:
        bad("This link is not valid. Please use the link from your email.", 404)
    return a


def _lock(t, aid):
    return t.one("""select a.*, r.track, r.requires_test from applications a left join open_roles r on r.title=a.role_applied
                    where a.id=%s for update of a""", (aid,))


def add_months(d, months):
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    return d.replace(year=y, month=m, day=min(d.day, calendar.monthrange(y, m)[1]))


# ===================================================================== picking and serving questions
def _pick_questions(t, track, role=None):
    """30 random questions: dedicated role banks draw 30 random from their 40-60 question pool; others draw balanced topics for their track."""
    ids = []
    r = (role or "").lower()
    dedicated_topic = None
    if "python" in r:
        dedicated_topic = "python_basics"
    elif "full stack" in r or "fullstack" in r:
        dedicated_topic = "fullstack"
    elif "frontend" in r:
        dedicated_topic = "frontend_dev"
    elif "software engineer" in r:
        dedicated_topic = "software_eng"
    elif "marketing" in r:
        dedicated_topic = "digital_marketing"
    elif "hr" in r or "operations" in r:
        dedicated_topic = "hr_ops"
    elif "ui/ux" in r or "uiux" in r or "designer" in r:
        dedicated_topic = "uiux_designer"

    if dedicated_topic:
        ids = [x["id"] for x in t.q(
            "select id from mcq_questions where active and track='cs' and topic=%s order by random() limit %s",
            (dedicated_topic, TOTAL_QUESTIONS),
        )]
    if len(ids) < TOTAL_QUESTIONS and not dedicated_topic:
        for topic, n in TRACK_QUOTAS.get(track, TRACK_QUOTAS["cs"]).items():
            ids += [x["id"] for x in t.q("select id from mcq_questions where active and track=%s and topic=%s order by random() limit %s", (track, topic, n))]
    if len(ids) < TOTAL_QUESTIONS:
        more = t.q("select id from mcq_questions where active and track=%s and id <> all(%s) order by random() limit %s", (track, ids or [0], TOTAL_QUESTIONS - len(ids)))
        ids += [x["id"] for x in more]
    if len(ids) < TOTAL_QUESTIONS:
        bad("The question bank is not ready yet. Please try again later.", 503)
    random.shuffle(ids)
    return ids


def _question_payload(t, att):
    idx = att["current_idx"]
    q = t.one("select id, question, option_a, option_b, option_c, option_d from mcq_questions where id=%s", (att["question_ids"][idx],))
    left = SECONDS_PER_QUESTION - (_now() - att["question_shown_at"]).total_seconds()
    return {"finished": False, "index": idx + 1, "total": len(att["question_ids"]), "seconds_per_question": SECONDS_PER_QUESTION,
            "seconds_left": max(0, round(left, 1)),
            "question": {"id": q["id"], "text": q["question"], "options": {k: q[f"option_{k}"] for k in "abcd"}}}


def _advance_expired(t, att):
    """Questions whose time ran out (tab closed, phone locked ...) are recorded as unanswered. The test runs in real time."""
    now, idx, shown, ids = _now(), att["current_idx"], att["question_shown_at"], att["question_ids"]
    moved = False
    while idx < len(ids) and now > shown + timedelta(seconds=SECONDS_PER_QUESTION + GRACE_SECONDS):
        t.run("insert into mcq_answers (attempt_id, question_id, answer, is_correct) values (%s,%s,null,false) on conflict do nothing", (att["id"], ids[idx]))
        idx += 1
        shown += timedelta(seconds=SECONDS_PER_QUESTION)
        moved = True
    if moved:
        att = t.one("update mcq_attempts set current_idx=%s, question_shown_at=%s where id=%s returning *", (idx, shown, att["id"]))
    return att


def _finish(t, a, att):
    """Mark the attempt done, update the applicant. Returns (result dict, email to send after the transaction commits)."""
    score = t.one("select count(*) c from mcq_answers where attempt_id=%s and is_correct", (att["id"],))["c"]
    passed = score >= PASS_MARK
    t.run("update mcq_attempts set finished_at=now(), score=%s, passed=%s where id=%s", (score, passed, att["id"]))
    used = a["mcq_attempts_used"]
    result = {"finished": True, "score": score, "total": len(att["question_ids"]), "pass_mark": PASS_MARK, "passed": passed,
              "attempt_no": att["attempt_no"], "cooldown_days": COOLDOWN.days}
    co, link = services.company(), dashboard_url()
    if passed:
        t.run("""update applications set mcq_stage='passed', offer_due_at=null, mcq_retry_after=null, pipeline='test_taken', status='test_taken',
                 auto_note=%s where id=%s""", (f"MCQ test passed: {score}/{len(att['question_ids'])} (attempt {att['attempt_no']})", a["id"]))
        mail = (f"You passed the test – {co}",
                f"Hi {a['name']},\n\nCongratulations! You scored {score}/{result['total']} and passed the assessment for {a['role_applied']}.\n\n"
                f"Our team is reviewing your score for shortlisting and will update you soon.\n"
                f"Your dashboard: {link}\n\n– {co}")
    elif used >= MAX_ATTEMPTS:
        retry = _now() + COOLDOWN
        t.run("""update applications set status='rejected', pipeline='rejected', mcq_stage='cooldown', mcq_retry_after=%s, auto_note=%s where id=%s""",
              (retry, f"MCQ test failed: {score}/{result['total']} on attempt {att['attempt_no']}; retry opens in 1 day", a["id"]))
        result.update(attempts_left=0, retry_after=retry)
        mail = (f"Test result – {co}",
                f"Hi {a['name']},\n\nYou scored {score}/{result['total']}; the pass mark is {PASS_MARK}. You have used both attempts for today.\n"
                f"You can attempt the test again after {_fmt(retry)} (24 hours). Revise the basics and try again.\n{link}\n\n– {co}")
    else:
        t.run("update applications set auto_note=%s where id=%s", (f"MCQ test: {score}/{result['total']} on attempt {att['attempt_no']}", a["id"]))
        result.update(attempts_left=MAX_ATTEMPTS - used)
        mail = None
    return result, (mail and (a["email"],) + mail)


def _send(mail):
    if mail:
        try:
            to, subj, body = mail[:3]
            html = mail[3] if len(mail) > 3 else None
            attachments = mail[4] if len(mail) > 4 else None
            mailer.send_mail(to, subj, body, attachments=attachments, html=html)
        except Exception:                                # noqa: BLE001 - never lose a test result because email failed
            pass


# ===================================================================== offer letter
def release_offer(a):
    """Turn 'passed' into 'offer_sent' once the next-day moment has arrived. Safe to call any number of times (also used by the cron job)."""
    if a["mcq_stage"] != "passed" or not a["offer_due_at"] or a["offer_due_at"] > _now():
        return a
    got = db.one("update applications set mcq_stage='offer_sent', offer_sent_at=now() where id=%s and mcq_stage='passed' returning *", (a["id"],))
    if not got:
        return db.one("select * from applications where id=%s", (a["id"],))
    co = services.company()
    marks = services.latest_marks(a["id"], db_mod=db)
    subj, body, html, attachments = services.build_offer_letter_email(got, co=co, marks=marks, subject=f"Your internship offer letter – {co}")
    _send((a["email"], subj, body, html, attachments))
    services.log_auto("offer_letter", f"Offer letter released to {a['name']} ({got['timeline_months']} months)", "application", a["id"])
    return got


def job_offer_letters():
    """Scheduled job: release every offer whose day has come."""
    n = 0
    for a in db.q("select * from applications where mcq_stage='passed' and offer_due_at <= now()"):
        before = a["mcq_stage"]
        if release_offer(a)["mcq_stage"] != before:
            n += 1
    return n


def internship_dashboard_data(a, stage=None, db_mod=db):
    """Build weekly GitHub progress, Day-1 repo, mentor info, weekly tasks, and final submission status."""
    stage = stage or a.get("mcq_stage")
    start_dt, end_dt, total_days, current_day = _internship_span(a)
    months = int(a.get("timeline_months") or 1)
    total_weeks = max(4, months * 4)
    current_week = min(total_weeks, max(1, ((current_day - 1) // 7) + 1))
    logs = db_mod.q("select day_no, completed, mentor_note, updated_at from intern_daily_logs where application_id=%s order by day_no", (a["id"],)) or []
    completed_days = [r["day_no"] for r in logs if r.get("completed")]
    weekly_updates = db_mod.q("select week_no, github_url, note, updated_at from intern_weekly_updates where application_id=%s order by week_no", (a["id"],)) or []
    uid = a.get("user_id") or a.get("applicant_user_id")
    mentor = db_mod.one("select m.name from users u join users m on m.id=u.mentor_id where u.id=%s", (uid,)) if uid else None
    weekly_tasks = (
        db_mod.q(
            """select ta.id, ta.status, t.title, t.description, t.due_date, t.max_points
               from task_assignments ta join tasks t on t.id=ta.task_id
               where ta.student_id=%s order by t.due_date, ta.id limit 20""",
            (uid,),
        )
        or []
    ) if uid else []
    sub_row = db_mod.one("select github_url, submitted_at, review_status, review_note, readme_confirmed from repo_submissions where application_id=%s", (a["id"],))
    repo_row = db_mod.one("select title, github_url, instructions from internship_repos where track=%s and timeline_months=%s and active", (a.get("track"), a.get("timeline_months")))
    import curriculum
    weekly_plan = curriculum.build_role_weekly_plan(a.get("role_applied"), months)
    return {
        "start_date": start_dt.isoformat(),
        "end_date": end_dt.isoformat(),
        "total_days": total_days,
        "current_day": current_day,
        "total_weeks": total_weeks,
        "current_week": current_week,
        "training_weeks": 2 if months >= 4 else 1,
        "role": a.get("role_applied"),
        "completed_days": completed_days,
        "completed_count": len(completed_days),
        "logs": logs,
        "weekly_updates": weekly_updates,
        "weekly_tasks": weekly_tasks,
        "weekly_plan": weekly_plan,
        "project_repo_url": a.get("project_repo_url"),
        "project_repo_saved_at": a.get("project_repo_saved_at"),
        "final_unlocked": current_day >= total_days or stage in ("submitted", "completed") or (sub_row or {}).get("review_status") == "changes_requested",
        "readme_confirmed": bool((sub_row or {}).get("readme_confirmed")),
        "submission": sub_row,
        "repo": repo_row,
        "help_email": "team.upstep@gmail.com",
        "mentor_name": mentor["name"] if mentor else None,
    }


# ===================================================================== dashboard data
def _program(a):
    if not a["requires_test"]:
        return {"enabled": False, "track": a["track"], "timeline_months": a["timeline_months"]}
    a = release_offer(a) | {"track": a["track"], "requires_test": True}
    now = _now()
    retry = a["mcq_retry_after"]
    waiting = bool(retry and retry > now)
    used = 0 if (retry and not waiting) else a["mcq_attempts_used"]
    open_att = db.one("select id, attempt_no from mcq_attempts where application_id=%s and finished_at is null", (a["id"],))
    history = db.q("select attempt_no, score, passed, finished_at from mcq_attempts where application_id=%s and finished_at is not null order by id", (a["id"],))
    stage = a["mcq_stage"]
    out = {"enabled": True, "track": a["track"], "role": a["role_applied"], "timeline_months": a["timeline_months"], "stage": stage,
           "status": a.get("status"), "pipeline": a.get("pipeline"),
           "rejected": a["pipeline"] == "rejected" and stage != "cooldown",
           "test": {"total": TOTAL_QUESTIONS, "seconds_per_question": SECONDS_PER_QUESTION, "pass_mark": PASS_MARK, "max_attempts": MAX_ATTEMPTS,
                    "cooldown_days": COOLDOWN.days, "attempts_used": used, "attempts_left": max(0, MAX_ATTEMPTS - used) if not waiting else 0,
                    "retry_after": retry if waiting else None, "in_progress": bool(open_att),
                    "can_start": stage in ("test_open", "cooldown") and not waiting and (bool(open_att) or used < MAX_ATTEMPTS),
                    "history": history}}
    if stage == "passed":
        out["offer_due_at"] = a["offer_due_at"]
    if stage in ("offer_sent", "training", "working", "submitted", "completed"):
        start = a["internship_started_at"]
        latest = history[-1] if history else None
        out["offer"] = {"ref": f"OFR-{a['id']:05d}", "name": a["name"], "role": a["role_applied"], "months": a["timeline_months"],
                        "issued_at": a["offer_sent_at"], "college": a["college"], "email": a["email"], "phone": a["phone"],
                        "score": latest["score"] if latest else None, "total": TOTAL_QUESTIONS if latest else None,
                        "shortlisted": True,
                        "letter": {"company": services.company(), "tagline": services.setting("tagline"), "email": services.setting("contact_email"),
                                   "address": services.setting("company_address"), "phone": services.setting("company_phone"),
                                   "signatory": services.setting("signatory_name") or services.company(),
                                   "signatory_title": services.setting("signatory_title") or "Programme Manager"}}
        if start:
            out["internship"] = {"started_at": start, "complete_by": add_months(start, a["timeline_months"])}
    if stage in ("training", "working", "submitted", "completed"):
        weeks = training_weeks(a["timeline_months"])
        done = {r["week_no"]: r["done_at"] for r in db.q("select week_no, done_at from training_progress where application_id=%s", (a["id"],))}
        out["training"] = {"total": len(weeks), "done": len(done), "started_at": a["training_started_at"], "finished_at": a["training_done_at"],
                           "weeks": [{"n": i, "title": w["title"], "text": w["text"], "items": w["items"], "done_at": done.get(i),
                                      "state": "done" if i in done else ("open" if stage == "training" and i == len(done) + 1 else "locked")}
                                     for i, w in enumerate(weeks, 1)]}
        dash = internship_dashboard_data(a, stage=stage, db_mod=db)
        out["dashboard"] = dash
        out["announcements"] = db.q("select id, title, body, created_at from announcements order by id desc limit 3") or []
    if stage in ("working", "submitted", "completed"):
        repo = db.one("select title, github_url, instructions from internship_repos where track=%s and timeline_months=%s and active", (a["track"], a["timeline_months"]))
        out["repo"] = repo                                   # ONLY the repo for this person's own timeline
        out["submission"] = db.one("select github_url, submitted_at, review_status, review_note, readme_confirmed from repo_submissions where application_id=%s", (a["id"],))
    if stage == "completed":
        out["certificate"] = db.one("select cert_no, issued_at, revoked_at from intern_certificates where application_id=%s", (a["id"],))
        out["completed_at"] = a["completed_at"]
    return out


@bp.get("/<token>/program")
@bp.get("/me/program", defaults={"token": None})
def program(token):
    return jsonify(_program(_load(token)))


# ===================================================================== the test
@bp.post("/<token>/mcq/start")
@bp.post("/me/mcq/start", defaults={"token": None})
def start(token):
    a = _load(token)
    if not a["requires_test"]:
        bad("This role does not have an online test.", 409)
    with db.tx() as t:
        a = _lock(t, a["id"])
        if a["pipeline"] == "rejected" and a["mcq_stage"] != "cooldown":
            bad("This application is closed.", 409)
        if a["mcq_stage"] not in ("test_open", "cooldown"):
            bad("You have already passed the test." if a["mcq_stage"] else "The test is not open for this application.", 409)
        att = t.one("select * from mcq_attempts where application_id=%s and finished_at is null for update", (a["id"],))
        if not att:
            used = a["mcq_attempts_used"]
            if a["mcq_retry_after"]:
                if a["mcq_retry_after"] > _now():
                    bad("You can take the test again after " + _fmt(a["mcq_retry_after"]) + ".", 409)
                used = 0                                         # the 1-day wait is over: allow a fresh attempt
            if used >= MAX_ATTEMPTS:
                bad("You have used all your attempts.", 409)
            ids = _pick_questions(t, a["track"] or "cs", role=a.get("role_applied"))
            next_no = t.one("select coalesce(max(attempt_no), 0) + 1 as n from mcq_attempts where application_id=%s", (a["id"],))["n"]
            att = t.one("insert into mcq_attempts (application_id, attempt_no, question_ids, question_shown_at) values (%s,%s,%s,%s) returning *", (a["id"], next_no, ids, _now()))
            if a["pipeline"] == "rejected":
                t.run("update applications set mcq_attempts_used=%s, mcq_retry_after=null, mcq_stage='test_open', status='new', pipeline='applied' where id=%s", (used + 1, a["id"]))
            else:
                t.run("update applications set mcq_attempts_used=%s, mcq_retry_after=null, mcq_stage='test_open' where id=%s", (used + 1, a["id"]))
            a["mcq_attempts_used"] = used + 1
        att = _advance_expired(t, att)
        if att["current_idx"] >= len(att["question_ids"]):
            result, mail = _finish(t, a, att)
        else:
            return jsonify(_question_payload(t, att))
    _send(mail)
    services.notify_admins_application(
        a,
        f"Given - {result['score']}/{result['total']} ({'Passed' if result['passed'] else 'Failed'})",
    )
    return jsonify(result)


@bp.post("/<token>/mcq/answer")
@bp.post("/me/mcq/answer", defaults={"token": None})
def answer(token):
    a = _load(token)
    body = request.get_json(silent=True) or {}
    ans = str(body.get("answer") or "").lower().strip()
    ans = ans if ans in ("a", "b", "c", "d") else None
    try:
        qid = int(body.get("question_id"))
    except (TypeError, ValueError):
        bad("Question missing.")
    with db.tx() as t:
        a = _lock(t, a["id"])
        att = t.one("select * from mcq_attempts where application_id=%s and finished_at is null for update", (a["id"],))
        if not att:
            bad("There is no test in progress.", 409)
        att = _advance_expired(t, att)                          # if this question already timed out, it is recorded as unanswered here
        if att["current_idx"] < len(att["question_ids"]):
            current = att["question_ids"][att["current_idx"]]
            if qid != current:                                  # out of sync (timed out meanwhile): hand back the real current question
                return jsonify({**_question_payload(t, att), "resync": True})
            correct = bool(ans) and t.one("select correct from mcq_questions where id=%s", (current,))["correct"] == ans
            t.run("insert into mcq_answers (attempt_id, question_id, answer, is_correct) values (%s,%s,%s,%s)", (att["id"], current, ans, correct))
            att = t.one("update mcq_attempts set current_idx=current_idx+1, question_shown_at=%s where id=%s returning *", (_now(), att["id"]))
        if att["current_idx"] < len(att["question_ids"]):
            return jsonify(_question_payload(t, att))
        result, mail = _finish(t, a, att)
    _send(mail)
    services.notify_admins_application(
        a,
        f"Given - {result['score']}/{result['total']} ({'Passed' if result['passed'] else 'Failed'})",
    )
    return jsonify(result)


# ===================================================================== internship: start + submit the GitHub link
@bp.post("/<token>/internship/start")
@bp.post("/me/internship/start", defaults={"token": None})
def start_internship(token):
    a = _load(token)
    a = release_offer(a) | {"requires_test": a["requires_test"]}
    if a["mcq_stage"] != "offer_sent":
        bad("Your offer letter is not available yet." if a["mcq_stage"] == "passed" else "You cannot start the internship yet.", 409)
    db.run("update applications set mcq_stage='training', internship_started_at=now(), training_started_at=now() where id=%s and mcq_stage='offer_sent'", (a["id"],))
    try:
        services.ensure_student_enrolled_for_intern(a["id"], how="accepted offer")
    except Exception:
        pass
    services.log_auto("internship_start", f"{a['name']} accepted the offer and started training ({a['timeline_months']} months)", "application", a["id"])
    return jsonify(ok=True)


@bp.post("/<token>/training/complete")
@bp.post("/me/training/complete", defaults={"token": None})
def complete_week(token):
    """Mark the next training week as done. Weeks go in order; finishing the last one unlocks the real-time project."""
    a = _load(token)
    try:
        n = int((request.get_json(silent=True) or {}).get("week"))
    except (TypeError, ValueError):
        bad("Choose a week.")
    unlocked = False
    with db.tx() as t:
        a = _lock(t, a["id"])
        if a["mcq_stage"] != "training":
            bad("Training is not open for you right now.", 409)
        total = len(training_weeks(a["timeline_months"]))
        done = t.one("select count(*) c from training_progress where application_id=%s", (a["id"],))["c"]
        if n <= done:
            bad("That week is already done.", 409)
        if n != done + 1 or n > total:
            bad("Finish the weeks in order.", 409)
        t.run("insert into training_progress (application_id, week_no) values (%s,%s)", (a["id"], n))
        if n == total:
            t.run("update applications set mcq_stage='working', training_done_at=now() where id=%s", (a["id"],))
            unlocked = True
    if unlocked:
        co = services.company()
        _send((a["email"], f"Training complete – your project is ready – {co}",
               f"Hi {a['name']},\n\nYou finished your training. Your real-time project is now open on your dashboard: {dashboard_url()}\n\n– {co}"))
        services.log_auto("training_done", f"{a['name']} finished training; project unlocked", "application", a["id"])
    return jsonify(ok=True, unlocked=unlocked)


def _internship_span(a):
    tz = current_app.config["TZ"]
    months = int(a.get("timeline_months") or 1)
    started = a.get("internship_started_at") or _now()
    start_dt = started.astimezone(tz).date() if hasattr(started, "astimezone") else started
    end_dt = add_months(start_dt, months)
    total_days = max(1, (end_dt - start_dt).days)
    today_dt = _now().astimezone(tz).date()
    current_day = min(total_days, max(1, (today_dt - start_dt).days + 1))
    return start_dt, end_dt, total_days, current_day


@bp.post("/<token>/internship/repo")
@bp.post("/me/internship/repo", defaults={"token": None})
def save_project_repo(token):
    """Save the Day-1 GitHub repository link right after accepting the offer."""
    a = _load(token)
    if a["mcq_stage"] not in ("training", "working", "submitted"):
        bad("Accept the offer first.", 409)
    url = str((request.get_json(silent=True) or {}).get("github_url") or "").strip()
    if not valid_link(a["track"], url):
        bad("Paste the link of your GitHub repository, for example https://github.com/your-name/your-project" if a["track"] == "cs"
            else "Paste a link to your work: GitHub, Google Drive / Docs / Sheets, OneDrive, Notion, Dropbox or Canva.")
    db.run("update applications set project_repo_url=%s, project_repo_saved_at=now() where id=%s", (url, a["id"]))
    services.log_auto("repo_linked", f"{a['name']} saved Day-1 repo {url}", "application", a["id"])
    return jsonify(ok=True, project_repo_url=url)


@bp.post("/<token>/internship/weekly")
@bp.post("/me/internship/weekly", defaults={"token": None})
def save_weekly_update(token):
    """Save a weekly GitHub repo update and note for the mentor."""
    a = _load(token)
    if a["mcq_stage"] not in ("training", "working", "submitted"):
        bad("Accept the offer first.", 409)
    body = request.get_json(silent=True) or {}
    try:
        week_no = int(body.get("week_no"))
    except (TypeError, ValueError):
        bad("Choose a valid week.")
    _, _, total_days, current_day = _internship_span(a)
    total_weeks = max(4, int(a.get("timeline_months") or 1) * 4)
    current_week = min(total_weeks, max(1, ((current_day - 1) // 7) + 1))
    if week_no < 1 or week_no > total_weeks:
        bad("Invalid week number.")
    if week_no > current_week:
        bad(f"Week {week_no} opens later. You are currently in Week {current_week}.", 409)
    url = str(body.get("github_url") or "").strip()
    if not valid_link(a["track"], url):
        bad("Paste the link of your GitHub repository, for example https://github.com/your-name/your-project" if a["track"] == "cs"
            else "Paste a link to your work: GitHub, Google Drive / Docs / Sheets, OneDrive, Notion, Dropbox or Canva.")
    note = str(body.get("note") or "").strip()[:1500]
    db.run(
        """insert into intern_weekly_updates (application_id, week_no, github_url, note, updated_at)
           values (%s,%s,%s,%s,now())
           on conflict (application_id, week_no)
           do update set github_url=excluded.github_url, note=excluded.note, updated_at=now()""",
        (a["id"], week_no, url, note or None),
    )
    if not a.get("project_repo_url"):
        db.run("update applications set project_repo_url=%s, project_repo_saved_at=now() where id=%s", (url, a["id"]))
    uid = a.get("user_id") or a.get("applicant_user_id")
    if uid:
        try:
            ch = db.one("select id from chat_channels where student_id=%s order by id limit 1", (uid,))
            if ch:
                db.run("insert into messages (channel_id, sender_id, body) values (%s,%s,%s)",
                       (ch["id"], uid, f"[Week {week_no} GitHub update] {note or 'Updated repo'} - {url}"))
        except Exception:
            pass
    try:
        recipients = []
        if uid:
            m = db.one("select m.email from users u join users m on m.id=u.mentor_id where u.id=%s and m.is_active", (uid,))
            if m and m.get("email") and not m["email"].lower().endswith((".test", "@example.com", "@example.org", "@example.net")):
                recipients.append(m["email"])
        if not recipients:
            recipients = services.admin_notification_emails()
        co = services.company()
        for to in recipients:
            mailer.send_mail(
                to,
                f"Week {week_no} GitHub update: {a['name']} - {a['role_applied']}",
                f"Intern: {a['name']} ({a['email']})\nRole: {a['role_applied']}\nWeek: {week_no} of {total_weeks}\nRepo: {url}\n"
                + (f"Update: {note}\n" if note else "")
                + f"\n- {co}",
            )
    except Exception:
        pass
    services.log_auto("weekly_update", f"{a['name']} updated Week {week_no} GitHub repo", "application", a["id"])
    return jsonify(ok=True, week_no=week_no, github_url=url, note=note or None)


@bp.post("/<token>/internship/day")
@bp.post("/me/internship/day", defaults={"token": None})
def save_daily_progress(token):
    """Toggle daily completion checkbox and/or send a daily progress message to mentor."""
    a = _load(token)
    if a["mcq_stage"] not in ("training", "working", "submitted"):
        bad("Accept the offer first.", 409)
    body = request.get_json(silent=True) or {}
    try:
        day_no = int(body.get("day_no"))
    except (TypeError, ValueError):
        bad("Choose a valid day.")
    _, _, total_days, current_day = _internship_span(a)
    if day_no < 1 or day_no > total_days:
        bad("Invalid day number.")
    if day_no > current_day:
        bad("You can only mark or update days up to today.", 409)

    has_completed = "completed" in body
    completed = bool(body.get("completed")) if has_completed else None
    has_note = "mentor_note" in body
    note = str(body.get("mentor_note") or "").strip()[:1500] if has_note else None
    if has_note and not note:
        bad("Write a short update message for your mentor before sending.")

    existing = db.one("select completed, mentor_note from intern_daily_logs where application_id=%s and day_no=%s", (a["id"], day_no))
    final_completed = completed if has_completed else (bool(existing["completed"]) if existing else True)
    final_note = note if has_note else (existing["mentor_note"] if existing else None)
    db.run(
        """insert into intern_daily_logs (application_id, day_no, completed, mentor_note, updated_at)
           values (%s,%s,%s,%s,now())
           on conflict (application_id, day_no)
           do update set completed=excluded.completed, mentor_note=excluded.mentor_note, updated_at=now()""",
        (a["id"], day_no, final_completed, final_note),
    )

    if has_note and note:
        uid = a.get("user_id") or a.get("applicant_user_id")
        if uid:
            try:
                ch = db.one("select id from chat_channels where student_id=%s order by id limit 1", (uid,))
                if ch:
                    db.run("insert into messages (channel_id, sender_id, body) values (%s,%s,%s)",
                           (ch["id"], uid, f"[Day {day_no} update] {note}"))
            except Exception:
                pass
        try:
            recipients = []
            if uid:
                m = db.one("select m.email from users u join users m on m.id=u.mentor_id where u.id=%s and m.is_active", (uid,))
                if m and m.get("email") and not m["email"].lower().endswith((".test", "@example.com", "@example.org", "@example.net")):
                    recipients.append(m["email"])
            if not recipients:
                recipients = services.admin_notification_emails()
            co = services.company()
            repo_line = f"Repo: {a['project_repo_url']}\n" if a.get("project_repo_url") else ""
            for to in recipients:
                mailer.send_mail(
                    to,
                    f"Day {day_no} progress update: {a['name']} - {a['role_applied']}",
                    f"Intern: {a['name']} ({a['email']})\n"
                    f"Role: {a['role_applied']}\n"
                    f"Day: Day {day_no} of {total_days}\n"
                    f"{repo_line}"
                    f"Update: {note}\n\n- {co}",
                )
        except Exception:
            pass
        services.log_auto("daily_update", f"{a['name']} sent Day {day_no} update to mentor", "application", a["id"])
    return jsonify(ok=True, day_no=day_no, completed=final_completed, mentor_note=final_note)


@bp.post("/<token>/internship/submit")
@bp.post("/me/internship/submit", defaults={"token": None})
def submit_repo(token):
    a = _load(token)
    if a["mcq_stage"] == "completed":
        bad("Your project is already approved. Congratulations!", 409)
    _, _, total_days, current_day = _internship_span(a)
    if a["mcq_stage"] == "training" and current_day < total_days:
        bad("Final submission opens on the last day of your internship.", 409)
    if a["mcq_stage"] not in ("training", "working", "submitted"):
        bad("Start your internship first.", 409)
    body = request.get_json(silent=True) or {}
    if "readme_confirmed" in body and not body.get("readme_confirmed"):
        bad("Please confirm your GitHub repository includes a proper README.md file.")
    readme_ok = bool(body.get("readme_confirmed", False))
    url = str(body.get("github_url") or "").strip()
    if not valid_link(a["track"], url):
        bad("Paste the link of your GitHub repository, for example https://github.com/your-name/your-project" if a["track"] == "cs"
            else "Paste a link to your work: GitHub, Google Drive / Docs / Sheets, OneDrive, Notion, Dropbox or Canva.")
    with db.tx() as t:
        t.run("""insert into repo_submissions (application_id, github_url, readme_confirmed) values (%s,%s,%s)
                 on conflict (application_id) do update set github_url=excluded.github_url, readme_confirmed=excluded.readme_confirmed,
                 submitted_at=now(), review_status='submitted', review_note=null""", (a["id"], url, readme_ok))
        t.run("update applications set mcq_stage='submitted' where id=%s", (a["id"],))
    services.log_auto("repo_submitted", f"{a['name']} submitted {url}", "application", a["id"])
    return jsonify(ok=True)


# ===================================================================== completion certificate
def issue_certificate(a):
    """Issue (once) the project-completion certificate for this application. Called when the admin approves the project."""
    row = db.one("select * from intern_certificates where application_id=%s", (a["id"],))
    if row:
        return row
    repo = db.one("select title from internship_repos where track=%s and timeline_months=%s", (a.get("track"), a["timeline_months"]))
    row = db.one("""insert into intern_certificates (cert_no, application_id, holder, role, months, project_title) values (%s,%s,%s,%s,%s,%s)
                    on conflict (application_id) do nothing returning *""",
                 (services.new_cert_no(), a["id"], a["name"], a["role_applied"], a["timeline_months"], repo["title"] if repo else None))
    if not row:
        return db.one("select * from intern_certificates where application_id=%s", (a["id"],))
    co = services.company()
    _send((a["email"], f"Your completion certificate – {co}",
           f"Hi {a['name']},\n\nCongratulations! Your project was approved and you completed the {a['timeline_months']}-month {a['role_applied']} internship.\n"
           f"View and print your certificate: {services.site_url()}/certificate/{row['cert_no']}\n"
           f"Anyone can verify it at: {services.site_url()}/verify/{row['cert_no']}\n\n– {co}"))
    services.log_auto("certificate_issued", f"{a['name']}: completion certificate {row['cert_no']}", "application", a["id"])
    return row


@bp.get("/<token>/completion-form")
def get_completion_form(token):
    a = _load(token)
    cert = db.one("select cert_no, issued_at from intern_certificates where application_id=%s", (a["id"],))
    return jsonify(
        name=a["name"],
        email=a["email"],
        role=a["role_applied"],
        duration=f"{a['timeline_months']} month{'s' if int(a.get('timeline_months') or 1) > 1 else ''}",
        mcq_stage=a.get("mcq_stage"),
        upi_id=os.environ.get("UPI_ID", "upstep@upi"),
        upi_name=services.company(),
        cert_no=cert["cert_no"] if cert else None,
    )


@bp.post("/<token>/completion-form")
def submit_completion_form(token):
    a = _load(token)
    if a.get("mcq_stage") not in ("completion_form", "submitted", "completed"):
        bad("Your final submission must be approved by the admin first.", 409)
    b = request.get_json(silent=True) or {}
    name = str(b.get("name") or a["name"]).strip()[:120]
    email = str(b.get("email") or a["email"]).strip()[:160]
    role = str(b.get("role") or a["role_applied"]).strip()[:120]
    duration = str(b.get("duration") or f"{a['timeline_months']} months").strip()[:60]
    payment_ref = str(b.get("payment_ref") or "").strip()[:120]
    if not name or not email or not role or not duration:
        bad("Please fill in your name, email ID, role, and duration.")
    if not payment_ref:
        bad("Please enter your Scan & Pay transaction / UTR reference ID after payment.")
    db.run(
        "update applications set name=%s, role_applied=%s, mcq_stage='completed', completed_at=coalesce(completed_at, now()) where id=%s",
        (name, role, a["id"]),
    )
    a_updated = db.one("select a.*, r.track from applications a left join open_roles r on r.title=a.role_applied where a.id=%s", (a["id"],)) or a
    cert = issue_certificate(a_updated)
    services.log_auto("completion_form_submitted", f"{name} submitted completion form (ref: {payment_ref}); certificate {cert['cert_no']}", "application", a["id"])
    return jsonify(ok=True, cert_no=cert["cert_no"])
