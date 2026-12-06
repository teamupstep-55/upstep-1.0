"""Admin screens for the internship programme: repos per track + timeline, MCQ results, submitted GitHub links."""
from flask import Blueprint, jsonify, request

import automation
import db
import mailer
import services
from routes import mcq
from security import auth, bad, text

bp = Blueprint("intern_admin", __name__, url_prefix="/api/staff/internship")


@bp.get("")
@auth("admin")
def overview():
    repos = db.q("select * from internship_repos order by track, timeline_months")
    submissions = db.q("""select s.id, s.github_url, s.submitted_at, s.review_status, s.review_note, s.readme_confirmed, a.name, a.email, a.role_applied, a.timeline_months, a.mcq_stage,
                                 a.user_id,
                                 (select cert_no from intern_certificates c where c.application_id=a.id) as cert_no,
                                 (select count(*) from task_assignments ta where ta.student_id=a.user_id and (ta.unlock_date is null or ta.unlock_date <= current_date)) as tasks_total,
                                 (select count(*) from task_assignments ta where ta.student_id=a.user_id and ta.status='approved' and (ta.unlock_date is null or ta.unlock_date <= current_date)) as tasks_approved
                          from repo_submissions s join applications a on a.id=s.application_id order by s.submitted_at desc limit 200""")
    for sub in submissions:
        sub["ready_for_admin_approval"] = (sub.get("tasks_total") or 0) == 0 or (sub.get("tasks_approved") or 0) >= (sub.get("tasks_total") or 0)
    candidates = db.q("""select a.id, a.name, a.email, a.role_applied, a.timeline_months, a.mcq_stage, a.mcq_attempts_used, a.mcq_retry_after,
                                a.offer_due_at, a.offer_sent_at, a.internship_started_at, a.completed_at, a.project_repo_url,
                                (select count(*) from training_progress p where p.application_id=a.id) as weeks_done,
                                (select count(*) from intern_daily_logs d where d.application_id=a.id and d.completed) as days_done,
                                (select cert_no from intern_certificates c where c.application_id=a.id) as cert_no,
                                (select max(score) from mcq_attempts m where m.application_id=a.id and m.finished_at is not null) as best_score,
                                (select count(*) from repo_submissions s where s.application_id=a.id) as submitted
                         from applications a where a.mcq_stage is not null order by a.created_at desc limit 300""")
    topics = db.q("select topic, count(*) n from mcq_questions where active group by topic order by topic")
    return jsonify(repos=repos, submissions=submissions, candidates=candidates, question_bank=topics)


@bp.post("/repos")
@auth("admin")
def save_repo():
    b = request.get_json(silent=True) or {}
    track = b.get("track")
    try:
        months = int(b.get("timeline_months"))
    except (TypeError, ValueError):
        months = 0
    if track not in ("cs", "commerce") or months not in (1, 3, 4, 6):
        bad("Choose a track and a timeline of 1, 3, 4 or 6 months.")
    title = text(b, "title", 120, True, "Title")
    url = text(b, "github_url", 300, True, "GitHub link")
    if track == "cs" and not url.startswith("https://github.com/"):
        bad("The repo link must start with https://github.com/")
    if not url.startswith("https://"):
        bad("The link must start with https://")
    db.run("""insert into internship_repos (track, timeline_months, title, github_url, instructions, active) values (%s,%s,%s,%s,%s,%s)
              on conflict (track, timeline_months) do update set title=excluded.title, github_url=excluded.github_url,
              instructions=excluded.instructions, active=excluded.active""",
           (track, months, title, url, text(b, "instructions", 4000), bool(b.get("active", True))))
    return jsonify(ok=True), 201


@bp.delete("/repos/<int:rid>")
@auth("admin")
def delete_repo(rid):
    db.run("delete from internship_repos where id=%s", (rid,))
    return jsonify(ok=True)


@bp.post("/submissions/<int:sid>/review")
@auth("admin")
def review(sid):
    """Approve = successful completion: the intern's stage becomes 'completed' and the completion certificate is issued (once).
    Ask for changes = the intern goes back to 'working' and can submit a new link."""
    b = request.get_json(silent=True) or {}
    status = b.get("status")
    if status not in ("approved", "changes_requested"):
        bad("Choose approved or changes requested.")
    a = db.one("""select a.*, r.track from repo_submissions s join applications a on a.id=s.application_id
                  left join open_roles r on r.title=a.role_applied where s.id=%s""", (sid,))
    if not a:
        bad("Submission not found.", 404)
    if a["mcq_stage"] == "completed":
        bad("This project is already approved and the certificate is issued.", 409)
    db.run("update repo_submissions set review_status=%s, review_note=%s where id=%s", (status, text(b, "note", 1000) or None, sid))
    cert = None
    if status == "approved":
        uid = a.get("user_id") or a.get("applicant_user_id")
        if uid:
            counts = db.one(
                """select count(*) as total, count(*) filter (where status='approved') as approved
                   from task_assignments where student_id=%s and (unlock_date is null or unlock_date <= current_date)""",
                (uid,),
            )
            if counts and (counts["total"] or 0) > (counts["approved"] or 0):
                bad("Cannot approve final certificate yet: the student must complete all tasks and the assigned mentor must approve all of them first.", 409)
        db.run("update applications set mcq_stage='completion_form', completed_at=coalesce(completed_at, now()) where id=%s", (a["id"],))
        tok = automation.ensure_token(a["id"])
        co = services.company()
        form_url = f"{services.site_url()}/completion-form/{tok}"
        mailer.send_mail(
            a["email"],
            f"Congratulations on completing your internship – Final Form ({co})",
            f"Hi {a['name']},\n\n"
            f"Congratulations on completing all your tasks and finishing your {a['timeline_months']}-month {a['role_applied']} internship at {co}!\n\n"
            f"Please complete the final completion form (Name, Email ID, Role, Duration, Scan & Pay, and Submit) here:\n"
            f"{form_url}\n\n"
            f"Once you submit the form, your Completion Letter will be generated and emailed to you.\n\n– {co}",
        )
        services.log_auto("final_approved_form_sent", f"{a['name']} final internship approved; completion form emailed", "application", a["id"])
        return jsonify(ok=True, form_sent=True, cert_no=None)
    else:
        db.run("update applications set mcq_stage='working' where id=%s and mcq_stage='submitted'", (a["id"],))
        services.log_auto("changes_requested", f"Changes requested for {a['name']}'s project", "application", a["id"])
    return jsonify(ok=True, cert_no=cert["cert_no"] if cert else None)
