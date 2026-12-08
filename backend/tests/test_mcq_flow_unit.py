import os
import sys
from datetime import datetime, timedelta, timezone

from flask import Flask

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from routes import mcq, staff


class _Tx:
    def __init__(self, score):
        self.score = score
        self.runs = []

    def one(self, sql, params=()):
        if "count(*) c from mcq_answers" in sql:
            return {"c": self.score}
        return {}

    def run(self, sql, params=()):
        self.runs.append((sql, params))


def test_pass_21_marks_awaits_admin_shortlist_and_does_not_schedule_offer(monkeypatch):
    app = Flask(__name__)
    app.config.update(TZ=timezone.utc)
    monkeypatch.setattr(mcq.services, "company", lambda: "UpStep")
    monkeypatch.setattr(mcq.services, "site_url", lambda: "https://upstep.test")

    t = _Tx(score=21)
    a = {"id": 10, "name": "Priya", "email": "priya@example.com", "role_applied": "Full Stack Developer", "timeline_months": 3, "mcq_attempts_used": 1}
    att = {"id": 5, "attempt_no": 1, "question_ids": list(range(1, 31))}

    with app.app_context():
        result, mail = mcq._finish(t, a, att)

    assert result["passed"] is True
    assert result["score"] == 21
    assert "offer_due_at" not in result
    update_sql, update_params = t.runs[1]
    assert "mcq_stage='passed'" in update_sql
    assert "offer_due_at=null" in update_sql
    assert "status='test_taken'" in update_sql
    assert "pipeline='test_taken'" in update_sql
    assert mail[0] == "priya@example.com"


def test_fail_under_21_allows_second_attempt_then_cooldown_24h(monkeypatch):
    app = Flask(__name__)
    app.config.update(TZ=timezone.utc)
    monkeypatch.setattr(mcq.services, "company", lambda: "UpStep")
    monkeypatch.setattr(mcq.services, "site_url", lambda: "https://upstep.test")

    # Attempt 1 fails: 1 attempt left today, no cooldown yet
    t1 = _Tx(score=18)
    a1 = {"id": 11, "name": "Rohan", "email": "rohan@example.com", "role_applied": "Frontend Developer", "timeline_months": 3, "mcq_attempts_used": 1}
    att1 = {"id": 6, "attempt_no": 1, "question_ids": list(range(1, 31))}
    with app.app_context():
        res1, mail1 = mcq._finish(t1, a1, att1)
    assert res1["passed"] is False
    assert res1["attempts_left"] == 1
    assert "retry_after" not in res1
    assert mail1 is None

    # Attempt 2 fails: triggers 24-hour cooldown
    t2 = _Tx(score=20)
    a2 = {"id": 11, "name": "Rohan", "email": "rohan@example.com", "role_applied": "Frontend Developer", "timeline_months": 3, "mcq_attempts_used": 2}
    att2 = {"id": 7, "attempt_no": 2, "question_ids": list(range(1, 31))}

    before = datetime.now(timezone.utc)
    with app.app_context():
        result, mail = mcq._finish(t2, a2, att2)

    assert result["passed"] is False
    assert result["score"] == 20
    assert result["attempts_left"] == 0
    assert result["cooldown_days"] == 1
    assert timedelta(hours=23, minutes=59) <= (result["retry_after"] - before) <= timedelta(days=1, minutes=1)

    update_sql, _ = t2.runs[1]
    assert "status='rejected'" in update_sql
    assert "pipeline='rejected'" in update_sql
    assert "mcq_stage='cooldown'" in update_sql
    assert mail[0] == "rohan@example.com"


def test_program_cooldown_allows_retry_after_1_day(monkeypatch):
    app = Flask(__name__)
    app.config.update(TZ=timezone.utc)
    monkeypatch.setattr(mcq.db, "one", lambda *args, **kwargs: None)
    monkeypatch.setattr(mcq.db, "q", lambda *args, **kwargs: [{"attempt_no": 1, "score": 14, "passed": False, "finished_at": datetime.now(timezone.utc)}])

    base_app = {
        "id": 12, "name": "Asha", "email": "asha@example.com", "phone": "9999999999", "college": "COEP",
        "role_applied": "Data Analyst", "timeline_months": 3, "track": "cs", "requires_test": True,
        "pipeline": "rejected", "mcq_stage": "cooldown", "mcq_attempts_used": 2, "offer_due_at": None,
        "mcq_retry_after": datetime.now(timezone.utc) + timedelta(hours=12),
    }

    with app.app_context():
        during_wait = mcq._program(dict(base_app))
        assert during_wait["rejected"] is False
        assert during_wait["test"]["can_start"] is False
        assert during_wait["test"]["retry_after"] is not None

        base_app["mcq_retry_after"] = datetime.now(timezone.utc) - timedelta(minutes=1)
        after_wait = mcq._program(dict(base_app))
        assert after_wait["rejected"] is False
        assert after_wait["test"]["can_start"] is True
        assert after_wait["test"]["attempts_left"] == 2


def test_patch_application_reports_email_status_and_supports_resend(monkeypatch):
    app = Flask(__name__)
    app.config.update(SECRET_KEY="test-secret", TOKEN_HOURS=12, SITE_URL="https://upstep.test", TZ=timezone.utc)
    app.register_blueprint(staff.bp)

    row = {
        "id": 14, "name": "Lily", "email": "lily@example.com", "role_applied": "Backend Developer (Python)",
        "status": "shortlisted", "pipeline": "shortlisted", "mcq_stage": "passed", "timeline_months": 3, "admin_note": "",
    }
    sql_runs = []
    monkeypatch.setattr(
        staff.db,
        "one",
        lambda sql, params=(): (
            {"id": 5, "role": "mentor", "is_active": True}
            if "role='mentor'" in sql
            else {"id": 1, "role": "admin", "is_active": True}
            if "from users" in sql
            else dict(row)
        ),
    )
    monkeypatch.setattr(staff.db, "run", lambda sql, params=(): sql_runs.append((sql, params)))
    monkeypatch.setattr(staff, "site_settings", lambda: {"company_name": "UpStep"})
    monkeypatch.setattr(staff.services, "log_auto", lambda *a, **kw: None)

    sent = []
    monkeypatch.setattr(staff.mailer, "send_mail", lambda to, subj, body, **kw: (sent.append((to, subj, body, kw.get("html"), kw.get("attachments"))) or "failed"))
    monkeypatch.setattr(staff.services, "latest_marks", lambda aid, db_mod=None: {"score": 28, "total": 30, "pct": 93.33})

    from security import make_token
    with app.app_context():
        tok = make_token({"id": 1, "role": "admin"})

    c = app.test_client()
    r = c.patch("/api/staff/applications/14", json={"status": "shortlisted", "send_email": True, "take_interview": False, "mentor_id": 5},
                headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 200
    assert r.json["email_status"] == "failed"
    assert r.json["offer_released"] is True
    assert "mcq_stage='offer_sent'" in sql_runs[-1][0]
    assert len(sent) == 1
    assert sent[0][0] == "lily@example.com"
    assert sent[0][1].startswith("You are shortlisted")
    assert "28/30 (93.3%)" in sent[0][2]
    assert "shortlisted and selected" in sent[0][2]
    assert "Actions Required:" in sent[0][2]
    assert sent[0][3] is None
    assert sent[0][4] and sent[0][4][0][0] == "Offer-Letter-OFR-00014.pdf"
    assert sent[0][4][0][1] == "application/pdf"
    assert sent[0][4][0][2].startswith(b"%PDF-")

    r2 = c.patch("/api/staff/applications/14", json={"status": "shortlisted", "send_email": True, "take_interview": True, "mentor_id": 5},
                 headers={"Authorization": f"Bearer {tok}"})
    assert r2.status_code == 200
    assert r2.json["offer_released"] is False
    assert "HR team will connect with you shortly regarding the interview process" in sent[1][2]


def test_program_includes_status_and_pipeline_and_test_results_returns_mcq(monkeypatch):
    app = Flask(__name__)
    app.config.update(SECRET_KEY="test-secret", TOKEN_HOURS=12, TZ=timezone.utc)
    app.register_blueprint(staff.bp)

    monkeypatch.setattr(mcq.db, "one", lambda *args, **kwargs: None)
    monkeypatch.setattr(mcq.db, "q", lambda *args, **kwargs: [])
    a = {
        "id": 15, "name": "Ritu", "email": "ritu@example.com", "phone": "4561239870", "college": "modern",
        "role_applied": "Full Stack Developer", "timeline_months": 3, "track": "cs", "requires_test": True,
        "status": "shortlisted", "pipeline": "shortlisted", "mcq_stage": "test_open", "mcq_attempts_used": 0,
        "offer_due_at": None, "mcq_retry_after": None,
    }
    with app.app_context():
        prog = mcq._program(dict(a))
    assert prog["status"] == "shortlisted"
    assert prog["pipeline"] == "shortlisted"
    assert prog["test"]["can_start"] is True

    calls = iter([
        [{"row_key": "mcq-1", "submission_id": 1, "application_id": 14, "score": 28, "total_marks": 30,
          "percentage": 93.3, "passed": True, "submitted_at": "2026-12-05T06:41:00Z", "name": "Lily",
          "email": "lily@yopmail.com", "role_applied": "Backend Developer (Python)", "pipeline": "test_taken", "status": "test_taken"}],
        [],
    ])
    monkeypatch.setattr(staff.db, "one", lambda *args, **kwargs: {"id": 1, "role": "admin", "is_active": True})
    monkeypatch.setattr(staff.db, "q", lambda *args, **kwargs: next(calls))

    from security import make_token
    with app.app_context():
        tok = make_token({"id": 1, "role": "admin"})
    res = app.test_client().get("/api/staff/test-results", headers={"Authorization": f"Bearer {tok}"})
    assert res.status_code == 200
    assert len(res.json["results"]) == 1
    assert res.json["results"][0]["score"] == 28


def test_python_role_picks_30_random_from_60_python_basics():
    import mcq_bank
    assert len(mcq_bank.PYTHON_BANK) == 60
    rows = mcq_bank.rows_for_insert("cs")
    py_rows = [r for r in rows if r[1] == "python_basics"]
    assert len(py_rows) == 60
    assert len({r[2] for r in rows}) == len(rows)

    seen_sql = []

    class _PickTx:
        def q(self, sql, params=()):
            seen_sql.append((sql, params))
            return [{"id": i} for i in range(1, 31)]

    picked = mcq._pick_questions(_PickTx(), "cs", role="Backend Developer (Python)")
    assert len(picked) == 30
    assert len(seen_sql) == 1
    assert "topic=%s" in seen_sql[0][0] and seen_sql[0][1] == ("python_basics", 30)


def test_fullstack_role_picks_30_random_from_40_fullstack():
    import mcq_bank
    assert len(mcq_bank.FULLSTACK_BANK) == 40
    all_rows = mcq_bank.rows_for_insert("cs") + mcq_bank.rows_for_insert("commerce")
    fs_rows = [r for r in all_rows if r[1] == "fullstack"]
    assert len(fs_rows) == 40
    assert len({r[2] for r in all_rows}) == len(all_rows)

    seen_sql = []

    class _PickTx:
        def q(self, sql, params=()):
            seen_sql.append((sql, params))
            return [{"id": 100 + i} for i in range(1, 31)]

    picked = mcq._pick_questions(_PickTx(), "cs", role="Full Stack Developer")
    assert len(picked) == 30
    assert len(seen_sql) == 1
    assert "topic=%s" in seen_sql[0][0] and seen_sql[0][1] == ("fullstack", 30)


def test_notify_admins_application_skips_demo_emails_and_sends_short_notice(monkeypatch):
    import services
    app = Flask(__name__)
    app.config.update(SITE_URL="https://upstep.test", TZ=timezone.utc)
    monkeypatch.setattr(services, "company", lambda: "UpStep")

    sent = []
    monkeypatch.setattr(services.mailer, "send_mail", lambda to, subj, body, **kw: sent.append((to, subj, body)) or "sent")

    class _FakeDb:
        def q(self, sql, params=()):
            return [
                {"email": "admin@demo.test"},
                {"email": "admin@example.com"},
                {"email": "realadmin@gmail.com"},
                {"email": "REALADMIN@gmail.com"},
            ]

    row = {"name": "Aarav", "email": "aarav@yopmail.com", "role_applied": "Full Stack Developer"}
    with app.app_context():
        count = services.notify_admins_application(row, "Not given yet", db_mod=_FakeDb())
    assert count == 1
    assert len(sent) == 1
    assert sent[0][0] == "realadmin@gmail.com"
    assert sent[0][1] == "New application: Aarav - Full Stack Developer"
    assert "Applicant: Aarav (aarav@yopmail.com)" in sent[0][2]
    assert "Role Applied: Full Stack Developer" in sent[0][2]
    assert "Test Status: Not given yet" in sent[0][2]

    with app.app_context():
        services.notify_admins_application(row, "Given - 25/30 (Passed)", db_mod=_FakeDb())
    assert sent[1][1] == "Test update: Aarav - Full Stack Developer"
    assert "Test Status: Given - 25/30 (Passed)" in sent[1][2]


def test_question_timer_is_30_seconds():
    assert mcq.SECONDS_PER_QUESTION == 30
    class _QTx:
        def one(self, sql, params=()):
            return {"id": 1, "question": "Q?", "option_a": "A", "option_b": "B", "option_c": "C", "option_d": "D"}
    att = {"current_idx": 0, "question_ids": [1], "question_shown_at": datetime.now(timezone.utc)}
    payload = mcq._question_payload(_QTx(), att)
    assert payload["seconds_per_question"] == 30
    assert 28 <= payload["seconds_left"] <= 30


def test_new_role_banks_have_50_unique_questions_and_pick_30():
    import mcq_bank

    banks = {
        "Frontend Developer": (mcq_bank.FRONTEND_BANK, "frontend_dev"),
        "Software Engineer Intern": (mcq_bank.SOFTWARE_ENG_BANK, "software_eng"),
        "Digital Marketing": (mcq_bank.DIGITAL_MARKETING_BANK, "digital_marketing"),
        "HR & Operations": (mcq_bank.HR_OPS_BANK, "hr_ops"),
        "UI/UX Designer": (mcq_bank.UIUX_BANK, "uiux_designer"),
    }
    for role, (bank, topic) in banks.items():
        assert len(bank) == 50, f"{role} expected 50 questions, got {len(bank)}"
        assert len({q[1] for q in bank}) == 50, f"{role} has duplicate question text"

        class _RoleTx:
            def q(self, sql, params=()):
                if "topic=%s" in sql:
                    assert params[0] == topic
                    return [{"id": 5000 + i} for i in range(params[1])]
                return []

        ids = mcq._pick_questions(_RoleTx(), "cs", role=role)
        assert len(ids) == 30


def test_convert_upgrades_existing_applicant_user_and_blocks_existing_student(monkeypatch):
    import services
    from contextlib import contextmanager
    from flask import jsonify
    from security import ApiError

    app = Flask(__name__)
    app.config.update(SECRET_KEY="test-secret", TOKEN_HOURS=12, SITE_URL="https://upstep.test", TZ=timezone.utc)
    app.register_blueprint(staff.bp)
    app.register_error_handler(ApiError, lambda e: (jsonify(error=e.message), e.status))

    app_row = {
        "id": 22, "name": "Akanksha", "email": "akanksha@example.com", "phone": "9999999999",
        "college": "COEP", "role_applied": "Full Stack Developer", "user_id": None, "status": "shortlisted",
    }
    state = {"user_role": "applicant", "runs": []}

    class _Tx:
        def one(self, sql, params=()):
            state["runs"].append((sql, params))
            if "update users set role='student'" in sql:
                return {"id": 32}
            return {"id": 32}

        def run(self, sql, params=()):
            state["runs"].append((sql, params))

    @contextmanager
    def _fake_tx():
        yield _Tx()

    def _fake_db_one(sql, params=()):
        if "from users where id=%s and is_active" in sql:
            return {"id": 1, "name": "Admin", "role": "admin", "is_active": True}
        if "from applications where id=%s" in sql:
            return dict(app_row)
        if "select id, role from users where lower(email)=%s" in sql:
            return {"id": 32, "role": state["user_role"]}
        if "from users where id=%s and role='mentor'" in sql:
            return {"id": 5}
        return None

    monkeypatch.setattr(services.db, "one", _fake_db_one)
    monkeypatch.setattr(services.db, "tx", _fake_tx)
    monkeypatch.setattr(services, "pick_group", lambda mid: None)
    monkeypatch.setattr(services, "default_template_id", lambda: None)
    monkeypatch.setattr(services, "ensure_mentor_channel", lambda uid: None)
    monkeypatch.setattr(services, "apply_template", lambda uid, tpl, start: 0)
    monkeypatch.setattr(services, "latest_marks", lambda aid: None)
    monkeypatch.setattr(services, "company", lambda: "UpStep")
    monkeypatch.setattr(services, "log_auto", lambda *a, **kw: None)
    monkeypatch.setattr(services, "setting_int", lambda k, d=0: 0)
    monkeypatch.setattr(staff.db, "one", _fake_db_one)

    sent = []
    monkeypatch.setattr(services.mailer, "send_mail", lambda to, subj, body, **kw: sent.append((to, subj, body)) or "sent")

    from security import make_token
    with app.app_context():
        tok = make_token({"id": 1, "role": "admin"})

    c = app.test_client()
    r = c.post("/api/staff/applications/22/convert", json={"mentor_id": 5}, headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 200
    assert r.json["student_id"] == 32
    assert r.json["upgraded"] is True
    assert r.json["temp_password"] is None
    assert "Use the password you created when applying" in sent[0][2]

    # Already-student accounts with matching email (on a duplicate/other application) still return 409
    state["user_role"] = "student"
    r2 = c.post("/api/staff/applications/22/convert", json={"mentor_id": 5}, headers={"Authorization": f"Bearer {tok}"})
    assert r2.status_code == 409


def test_site_url_avoids_localhost_in_production_and_uses_request_host():
    import services

    app = Flask(__name__)
    app.config.update(SITE_URL="http://localhost:5173", RENDER_EXTERNAL_URL="", PRODUCTION=False, TESTING=False)
    with app.app_context():
        assert services.site_url() == "https://upstep-1-0.onrender.com"

    app.config.update(TESTING=True)
    with app.app_context():
        assert services.site_url() == "http://localhost:5173"

    with app.test_request_context("/api/staff/applications/22/shortlist", headers={"X-Forwarded-Host": "upstep-1-0.onrender.com", "X-Forwarded-Proto": "https"}):
        assert services.site_url() == "https://upstep-1-0.onrender.com"

    app.config.update(SITE_URL="http://localhost:5173", RENDER_EXTERNAL_URL="https://upstep-1-0.onrender.com", PRODUCTION=True)
    with app.app_context():
        assert services.site_url() == "https://upstep-1-0.onrender.com"

    app.config.update(SITE_URL="https://custom.upstep.in/", RENDER_EXTERNAL_URL="https://upstep-1-0.onrender.com", PRODUCTION=True)
    with app.app_context():
        assert services.site_url() == "https://custom.upstep.in"


def test_intern_dashboard_repo_daily_checkbox_mentor_note_and_final_submit(monkeypatch):
    from contextlib import contextmanager

    app = Flask(__name__)
    app.config.update(SECRET_KEY="test-secret", TOKEN_HOURS=12, SITE_URL="https://upstep.test", TZ=timezone.utc)
    app.register_blueprint(mcq.bp)

    app_state = {
        "id": 22, "name": "Akanksha", "email": "akanksha@example.com", "phone": "9999999999",
        "college": "COEP", "role_applied": "Full Stack Developer", "timeline_months": 1,
        "track": "cs", "requires_test": True, "mcq_stage": "training",
        "internship_started_at": datetime.now(timezone.utc),
        "training_started_at": datetime.now(timezone.utc), "training_done_at": None,
        "offer_sent_at": datetime.now(timezone.utc), "completed_at": None,
        "mcq_attempts_used": 1, "mcq_retry_after": None, "offer_due_at": None,
        "status": "shortlisted", "pipeline": "shortlisted", "user_id": 32, "applicant_user_id": 32,
        "project_repo_url": None, "project_repo_saved_at": None,
    }
    daily_logs = {}
    chats = []
    sent_mails = []

    class _Tx:
        def run(self, sql, params=()):
            if "insert into repo_submissions" in sql:
                app_state["submitted_url"] = params[1]
                app_state["readme_confirmed"] = params[2]
            elif "update applications set mcq_stage='submitted'" in sql:
                app_state["mcq_stage"] = "submitted"

    @contextmanager
    def _fake_tx():
        yield _Tx()

    def _fake_db_one(sql, params=()):
        if "from users where id=%s and is_active" in sql:
            return {"id": 32, "name": "Akanksha", "role": "applicant", "is_active": True}
        if "from applications a left join open_roles" in sql:
            return dict(app_state)
        if "from intern_daily_logs where application_id=%s and day_no=%s" in sql:
            return daily_logs.get(params[1])
        if "from users u join users m on m.id=u.mentor_id where u.id=%s and m.is_active" in sql:
            return {"email": "mentor@upstep.in"}
        if "from users u join users m on m.id=u.mentor_id" in sql:
            return {"name": "Prajakta"}
        if "from chat_channels where student_id=%s" in sql:
            return {"id": 9}
        if "from repo_submissions" in sql:
            return None
        return None

    def _fake_db_q(sql, params=()):
        if "from intern_daily_logs" in sql:
            return sorted(daily_logs.values(), key=lambda x: x["day_no"])
        return []

    def _fake_db_run(sql, params=()):
        if "update applications set project_repo_url=%s" in sql:
            app_state["project_repo_url"] = params[0]
        elif "insert into intern_daily_logs" in sql:
            _, day_no, comp, note = params
            daily_logs[day_no] = {"day_no": day_no, "completed": comp, "mentor_note": note, "updated_at": datetime.now(timezone.utc)}
        elif "insert into messages" in sql:
            chats.append(params)

    monkeypatch.setattr(mcq.db, "one", _fake_db_one)
    monkeypatch.setattr(mcq.db, "q", _fake_db_q)
    monkeypatch.setattr(mcq.db, "run", _fake_db_run)
    monkeypatch.setattr(mcq.db, "tx", _fake_tx)
    monkeypatch.setattr(mcq.services, "company", lambda: "UpStep")
    monkeypatch.setattr(mcq.services, "setting", lambda k, d="": "")
    monkeypatch.setattr(mcq.services, "log_auto", lambda *a, **kw: None)
    monkeypatch.setattr(mcq.mailer, "send_mail", lambda to, subj, body, **kw: sent_mails.append((to, subj, body)) or "sent")

    from security import ApiError, make_token
    from flask import jsonify
    app.register_error_handler(ApiError, lambda e: (jsonify(error=e.message), e.status))
    with app.app_context():
        tok = make_token({"id": 32, "role": "applicant"})
    hdr = {"Authorization": f"Bearer {tok}"}
    c = app.test_client()

    # 1. Program returns Day 1 dashboard + help email
    prog = c.get("/api/applicant/me/program", headers=hdr).json
    assert prog["dashboard"]["current_day"] == 1
    assert prog["dashboard"]["help_email"] == "team.upstep@gmail.com"
    assert prog["dashboard"]["final_unlocked"] is False

    # 2. Save Day-1 GitHub repo link
    r_repo = c.post("/api/applicant/me/internship/repo", headers=hdr, json={"github_url": "https://github.com/akanksha/my-project"})
    assert r_repo.status_code == 200
    assert app_state["project_repo_url"] == "https://github.com/akanksha/my-project"

    # 3. Future day checkbox is rejected, Day 1 checkbox + mentor update succeed
    assert c.post("/api/applicant/me/internship/day", headers=hdr, json={"day_no": 2, "completed": True}).status_code == 409
    r_day = c.post("/api/applicant/me/internship/day", headers=hdr, json={"day_no": 1, "completed": True, "mentor_note": "Set up repo and homepage"})
    assert r_day.status_code == 200
    assert daily_logs[1]["completed"] is True
    assert chats and "[Day 1 update] Set up repo and homepage" in chats[0][2]
    assert sent_mails and sent_mails[0][0] == "mentor@upstep.in"

    # 4. On last day, final submission requires README confirmation and stores link
    app_state["internship_started_at"] = datetime.now(timezone.utc) - timedelta(days=35)
    assert c.post("/api/applicant/me/internship/submit", headers=hdr, json={"github_url": "https://github.com/akanksha/my-project", "readme_confirmed": False}).status_code == 400
    r_sub = c.post("/api/applicant/me/internship/submit", headers=hdr, json={"github_url": "https://github.com/akanksha/my-project", "readme_confirmed": True})
    assert r_sub.status_code == 200
    assert app_state["mcq_stage"] == "submitted"
    assert app_state["readme_confirmed"] is True


def test_student_dashboard_includes_program_calendar_and_application_info(monkeypatch):
    from routes import student
    from datetime import date

    app = Flask(__name__)
    app.config.update(SECRET_KEY="test-secret", TOKEN_HOURS=12, SITE_URL="https://upstep.test", TZ=timezone.utc)
    app.register_blueprint(student.bp)

    def _one(sql, params=()):
        if "from users where id=%s and is_active" in sql:
            return {"id": 32, "name": "Akanksha", "role": "student", "is_active": True, "phase": "training",
                    "start_date": date.today(), "training_days": 30, "outcome": "in_progress", "mentor_id": 5}
        if "select name from users where id=%s" in sql:
            return {"name": "Prajakta"}
        if "from applications a left join open_roles" in sql:
            return {"id": 22, "name": "Akanksha", "role_applied": "Full Stack Developer", "timeline_months": 1,
                    "track": "cs", "mcq_stage": "training", "internship_started_at": datetime.now(timezone.utc),
                    "project_repo_url": "https://github.com/akanksha/app", "user_id": 32}
        if "from intern_daily_logs" in sql:
            return []
        return None

    def _q(sql, params=()):
        if "from intern_daily_logs" in sql:
            return [{"day_no": 1, "completed": True, "mentor_note": None}]
        if "from intern_weekly_updates" in sql:
            return [{"week_no": 1, "github_url": "https://github.com/akanksha/app", "note": "Setup done", "updated_at": None}]
        if "from task_assignments" in sql:
            return [{"id": 9, "status": "assigned", "title": "Week 1: Build API", "description": "Create endpoints", "due_date": date.today(), "max_points": 100}]
        return []

    monkeypatch.setattr(student.db, "one", _one)
    monkeypatch.setattr(student.db, "q", _q)
    monkeypatch.setattr(student, "performance_map", lambda ids: {32: {"total": 0, "approved": 0, "submitted": 0, "overdue": 0, "performance": None}})
    monkeypatch.setattr(student, "events_between", lambda *a, **kw: [])

    from security import make_token
    with app.app_context():
        tok = make_token({"id": 32, "role": "student"})
    r = app.test_client().get("/api/student/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 200
    assert r.json["application"]["role"] == "Full Stack Developer"
    assert r.json["program"]["total_days"] >= 28
    assert r.json["program"]["completed_days"] == [1]
    assert r.json["program"]["project_repo_url"] == "https://github.com/akanksha/app"
    assert r.json["program"]["total_weeks"] == 4
    assert r.json["program"]["current_week"] == 1
    assert len(r.json["program"]["weekly_tasks"]) == 1
    assert r.json["program"]["weekly_updates"][0]["week_no"] == 1


def test_weekly_github_update_endpoint_saves_and_guards_future_week(monkeypatch):
    from routes import mcq
    from security import ApiError

    app = Flask(__name__)
    app.config.update(SECRET_KEY="test-secret", TOKEN_HOURS=12, SITE_URL="https://upstep-1-0.onrender.com", TZ=timezone.utc)
    app.register_blueprint(mcq.bp)

    @app.errorhandler(ApiError)
    def _api_err(e):
        return {"error": e.message}, e.status

    app_row = {
        "id": 22, "name": "Akanksha", "email": "ak@example.com", "role_applied": "Full Stack Developer",
        "timeline_months": 1, "track": "cs", "mcq_stage": "training",
        "internship_started_at": datetime.now(timezone.utc),
        "project_repo_url": "https://github.com/akanksha/app", "user_id": 32,
    }
    monkeypatch.setattr(mcq, "_load", lambda token: dict(app_row))
    monkeypatch.setattr(mcq.services, "log_auto", lambda *a, **kw: None)
    monkeypatch.setattr(mcq.services, "admin_notification_emails", lambda: [])
    monkeypatch.setattr(mcq.mailer, "send_mail", lambda *a, **kw: None)

    saved = []
    monkeypatch.setattr(mcq.db, "one", lambda sql, params=(): None)
    monkeypatch.setattr(mcq.db, "run", lambda sql, params=(): saved.append((sql, params)))

    client = app.test_client()
    r1 = client.post("/api/applicant/me/internship/weekly", json={
        "week_no": 1,
        "github_url": "https://github.com/akanksha/app",
        "note": "Completed auth and API routes",
    })
    assert r1.status_code == 200
    assert r1.json["ok"] is True
    assert r1.json["week_no"] == 1
    assert any("insert into intern_weekly_updates" in sql for sql, _ in saved)

    r2 = client.post("/api/applicant/me/internship/weekly", json={
        "week_no": 2,
        "github_url": "https://github.com/akanksha/app",
        "note": "Too early",
    })
    assert r2.status_code == 409
    assert "opens later" in r2.json["error"].lower()


def test_remote_jobs_public_filters_and_admin_add(monkeypatch):
    from routes import jobs
    from security import ApiError, make_token

    app = Flask(__name__)
    app.config.update(SECRET_KEY="test-secret", TOKEN_HOURS=12, TZ=timezone.utc)
    app.register_blueprint(jobs.bp)

    @app.errorhandler(ApiError)
    def _api_err(e):
        return {"error": e.message}, e.status

    rows = [
        {"id": 2, "title": "Remote Python Engineer", "company": "Acme", "source": "linkedin", "category": "python",
         "job_type": "Remote", "location": "Worldwide Remote", "apply_url": "https://linkedin.com/jobs/view/1",
         "description": "Flask APIs", "featured": True, "fetched_at": datetime.now(timezone.utc)},
        {"id": 1, "title": "Remote React Developer", "company": "Google", "source": "google", "category": "frontend",
         "job_type": "Remote", "location": "Remote India", "apply_url": "https://careers.google.com/jobs/2",
         "description": "UI work", "featured": False, "fetched_at": datetime.now(timezone.utc)},
    ]

    def _one(sql, params=()):
        if "from users where id=%s and is_active" in sql:
            if params and params[0] == 32:
                return {"id": 32, "name": "Student", "role": "student", "is_active": True}
            return {"id": 1, "name": "Admin", "role": "admin", "is_active": True}
        if "select max(fetched_at) as m" in sql:
            return {"m": datetime.now(timezone.utc)}
        if "insert into remote_jobs" in sql:
            new_row = {
                "id": 3, "title": params[0], "company": params[1], "source": params[2], "category": params[3],
                "job_type": "Remote", "location": params[4], "apply_url": params[5], "description": params[6],
                "featured": params[7], "fetched_at": datetime.now(timezone.utc),
            }
            rows.insert(0, new_row)
            return new_row
        return None

    monkeypatch.setattr(jobs.db, "one", _one)
    monkeypatch.setattr(jobs.db, "q", lambda sql, params=(): list(rows))
    monkeypatch.setattr(jobs.db, "run", lambda sql, params=(): None)

    c = app.test_client()
    r = c.get("/api/jobs?source=linkedin&q=python")
    assert r.status_code == 200
    assert len(r.json["jobs"]) == 1
    assert r.json["jobs"][0]["company"] == "Acme"

    with app.app_context():
        admin_tok = make_token({"id": 1, "role": "admin"})
        student_tok = make_token({"id": 32, "role": "student"})

    # Non-admin cannot add curated jobs
    assert c.post("/api/staff/jobs", json={"title": "Test"}, headers={"Authorization": f"Bearer {student_tok}"}).status_code == 403

    # Admin adds curated LinkedIn remote job
    r_add = c.post(
        "/api/staff/jobs",
        json={"title": "Remote UI/UX Intern", "company": "Beta", "source": "linkedin", "category": "uiux",
              "apply_url": "https://www.linkedin.com/posts/hiring-remote", "location": "Remote"},
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert r_add.status_code == 201
    assert r_add.json["job"]["source"] == "linkedin"


def test_resume_roles_keyword_check_and_pdf_generation(monkeypatch):
    from routes import resume
    from security import ApiError, make_token

    app = Flask(__name__)
    app.config.update(SECRET_KEY="test-secret", TOKEN_HOURS=12, TZ=timezone.utc)
    app.register_blueprint(resume.bp)

    @app.errorhandler(ApiError)
    def _api_err(e):
        return {"error": e.message}, e.status

    monkeypatch.setattr(resume.db, "q", lambda sql, params=(): [{"title": "Backend Developer (Python)", "track": "cs"}])
    c = app.test_client()

    r_roles = c.get("/api/resume/roles")
    assert r_roles.status_code == 200
    assert r_roles.json["roles"][0]["title"] == "Backend Developer (Python)"
    assert "python" in r_roles.json["roles"][0]["keywords"]

    # Checking ATS score works without signing in
    r_chk = c.post("/api/resume/check", json={
        "role": "Backend Developer (Python)",
        "name": "Aarav Sharma",
        "email": "aarav@example.com",
        "phone": "9876543210",
        "github": "https://github.com/aarav",
        "skills": "Python, Flask, PostgreSQL, REST API, Git, GitHub",
        "projects": "- Built an API service reducing latency by 40% with pytest tests and JWT authentication",
        "education": "B.Tech Computer Science, COEP",
    })
    assert r_chk.status_code == 200
    assert r_chk.json["score"] >= 60
    assert "breakdown" in r_chk.json and len(r_chk.json["breakdown"]) == 5
    assert "python" in r_chk.json["matched_keywords"]
    assert "django" in r_chk.json["missing_keywords"]

    # Building/downloading PDF requires sign-in (401 without token)
    assert c.post("/api/resume/generate", json={"name": "Aarav Sharma", "email": "aarav@example.com", "role": "Backend Developer (Python)"}).status_code == 401

    monkeypatch.setattr("security.db.one", lambda sql, params=(): {"id": 77, "name": "Aarav Sharma", "role": "applicant", "is_active": True})
    with app.app_context():
        tok = make_token({"id": 77, "role": "applicant"})

    r_pdf = c.post(
        "/api/resume/generate",
        json={
            "name": "Aarav Sharma",
            "email": "aarav@example.com",
            "role": "Backend Developer (Python)",
            "skills": "Python, Flask, SQL",
            "projects": "- Built REST APIs",
        },
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert r_pdf.status_code == 200
    assert r_pdf.mimetype == "application/pdf"
    assert r_pdf.data.startswith(b"%PDF-")


def test_cron_jobs_only_syncs_and_removes_expired_jobs(monkeypatch):
    from routes import cron, jobs
    from security import ApiError

    app = Flask(__name__)
    app.config.update(CRON_SECRET="job-secret-123", TESTING=True)
    app.register_blueprint(cron.bp)

    @app.errorhandler(ApiError)
    def _api_err(e):
        return {"error": e.message}, e.status

    def _fake_fetch(url, timeout=8):
        if "greenhouse" in url:
            if "pubmatic" in url:
                return {"jobs": [{"id": 11, "title": "Software Engineer", "location": {"name": "Pune, India"}, "absolute_url": "https://boards.greenhouse.io/pubmatic/jobs/11"}]}
            return {"jobs": []}
        if "jobicy" in url:
            return {"jobs": [{"id": 21, "jobTitle": "Remote Python Dev", "companyName": "Acme", "url": "https://jobicy.com/21"}]}
        if "himalayas" in url:
            return {"jobs": []}
        if "remotive" in url:
            return {"jobs": [{"id": 101, "title": "Remote Python Dev", "company_name": "Acme", "url": "https://remotive.com/101"}]}
        return {"data": [{"slug": "arb-1", "remote": True, "title": "Remote React Dev", "company_name": "Beta", "url": "https://arbeitnow.com/1"}]}

    deleted = []
    monkeypatch.setattr(jobs, "_fetch_json", _fake_fetch)
    monkeypatch.setattr(jobs, "_is_url_gone", lambda url, timeout=5: "404" in url)
    monkeypatch.setattr(jobs.db, "one", lambda sql, params=(): {"id": 1})
    monkeypatch.setattr(
        jobs.db,
        "q",
        lambda sql, params=(): (
            [{"id": 88}] if "delete from remote_jobs" in sql
            else [{"id": 99, "apply_url": "https://careers.google.com/404"}] if "from remote_jobs where is_active" in sql
            else []
        ),
    )
    monkeypatch.setattr(jobs.db, "run", lambda sql, params=(): deleted.append(params))
    monkeypatch.setattr(cron, "allow", lambda *a, **kw: True)

    c = app.test_client()
    assert c.post("/api/cron/jobs").status_code == 403
    r = c.post("/api/cron/jobs", headers={"X-Cron-Key": "job-secret-123"})
    assert r.status_code == 200
    assert r.json["ok"] is True
    assert r.json["synced"] == 4
    assert r.json["removed"] == 5  # 4 feed deletions + 1 404 curated link
    assert deleted == [(99,)]


def test_student_otp_register_and_direct_apply(monkeypatch):
    import io
    from routes import auth_routes, public
    from security import ApiError

    app = Flask(__name__)
    app.config.update(SECRET_KEY="test-secret", TOKEN_HOURS=12, DEV_SHOW_OTP=True, TZ=timezone.utc)
    app.register_blueprint(auth_routes.bp)
    app.register_blueprint(public.bp)

    @app.errorhandler(ApiError)
    def _api_err(e):
        return {"error": e.message}, e.status

    otps = {}
    users = {}
    apps_saved = []
    mails = []
    admin_reg = []
    admin_app = []

    def _run(sql, params=()):
        if "insert into email_otps" in sql:
            otps[params[0]] = {"email": params[0], "code_hash": params[1], "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10)}
        elif "delete from email_otps" in sql:
            otps.pop(params[0], None)

    def _one(sql, params=()):
        if "from users where lower(email)=%s" in sql:
            return users.get(params[0])
        if "from users where id=%s and is_active" in sql:
            return next((u for u in users.values() if u["id"] == params[0]), None)
        if "from email_otps where email=%s" in sql:
            return otps.get(params[0])
        if "insert into users" in sql:
            u = {
                "id": 77, "name": params[0], "email": params[1], "phone": params[2], "password_hash": params[3],
                "role": "applicant", "is_active": True, "must_change_password": False, "email_verified": True,
                "track": params[4], "resume_path": params[5], "resume_name": params[6], "mentor_id": None,
            }
            users[params[1]] = u
            return u
        if "from open_roles where title=%s" in sql:
            return {"requires_test": True}
        if "from applications where lower(email)=%s" in sql:
            return None
        if "insert into applications" in sql:
            row = {"id": 99, "name": params[0], "email": params[1], "role_applied": params[4], "timeline_months": params[8]}
            apps_saved.append((row, params[6], params[7]))
            return row
        return None

    monkeypatch.setattr(auth_routes.db, "run", _run)
    monkeypatch.setattr(auth_routes.db, "one", _one)
    monkeypatch.setattr(public.db, "run", _run)
    monkeypatch.setattr(public.db, "one", _one)
    monkeypatch.setattr("security.db.one", _one)
    monkeypatch.setattr(auth_routes, "allow", lambda *a, **kw: True)
    monkeypatch.setattr(public, "allow", lambda *a, **kw: True)
    monkeypatch.setattr(auth_routes.mailer, "send_mail", lambda *a, **kw: mails.append(a) or "sent")
    monkeypatch.setattr(public.mailer, "send_mail", lambda *a, **kw: mails.append(a) or "sent")
    monkeypatch.setattr(auth_routes.services, "company", lambda: "UpStep")
    monkeypatch.setattr(auth_routes.services, "record_consent", lambda *a, **kw: None)
    monkeypatch.setattr(auth_routes.services, "notify_admins_registration", lambda u, **kw: admin_reg.append(u["email"]) or 1)
    monkeypatch.setattr(public.services, "record_consent", lambda *a, **kw: None)
    monkeypatch.setattr(public.services, "notify_admins_application", lambda r, st, **kw: admin_app.append(r["email"]) or 1)
    monkeypatch.setattr(public.ai, "screen_application", lambda *a, **kw: None)
    monkeypatch.setattr(public.automation, "status_link", lambda *a, **kw: "https://upstep.test/me")
    monkeypatch.setattr(public, "site_settings", lambda: {"company_name": "UpStep"})
    monkeypatch.setattr(auth_routes.storage, "validate_resume", lambda f: ("pdf", b"%PDF-1.4"))
    monkeypatch.setattr(auth_routes.storage, "save_resume", lambda ext, data: "stored/resume-77.pdf")

    c = app.test_client()
    r1 = c.post("/api/auth/send-otp", json={"name": "Riya", "email": "riya@example.com"})
    assert r1.status_code == 200
    otp = r1.json["dev_otp"]
    assert len(otp) == 6

    r2 = c.post("/api/auth/register-student", data={
        "name": "Riya", "email": "riya@example.com", "phone": "9876543210",
        "category": "commerce", "password": "Password1", "otp": otp, "accept_terms": "1",
        "resume": (io.BytesIO(b"%PDF-1.4"), "riya.pdf"),
    }, content_type="multipart/form-data")
    assert r2.status_code == 201
    assert r2.json["user"]["track"] == "commerce"
    assert r2.json["user"]["has_resume"] is True
    assert admin_reg == ["riya@example.com"]
    tok = r2.json["token"]

    # Registered student applies directly with only role + duration (no password or re-uploaded resume needed)
    r3 = c.post("/api/applications", data={"role": "Data Analyst", "timeline_months": "3", "accept_terms": "1"},
                headers={"Authorization": f"Bearer {tok}"}, content_type="multipart/form-data")
    assert r3.status_code == 201
    assert admin_app == ["riya@example.com"]
    assert apps_saved[0][1] == "stored/resume-77.pdf"
    assert apps_saved[0][2] == "riya.pdf"


def test_notify_admins_registration_sends_details(monkeypatch):
    import services
    app = Flask(__name__)
    app.config.update(SITE_URL="https://upstep.test", TZ=timezone.utc)
    monkeypatch.setattr(services, "company", lambda: "UpStep")
    reg_sent = []
    monkeypatch.setattr(services.mailer, "send_mail", lambda to, subj, body, **kw: reg_sent.append((to, subj, body)) or "sent")

    class _AdmDb:
        def q(self, sql, params=()):
            return [{"email": "realadmin@gmail.com"}]

    with app.app_context():
        cnt = services.notify_admins_registration(
            {"name": "Riya", "email": "riya@example.com", "phone": "9876543210", "track": "commerce", "resume_name": "riya.pdf"},
            db_mod=_AdmDb(),
        )
    assert cnt == 1
    assert reg_sent[0][0] == "realadmin@gmail.com"
    assert reg_sent[0][1] == "New student registered: Riya"
    assert "Category: Commerce" in reg_sent[0][2]
    assert "Resume: riya.pdf" in reg_sent[0][2]


def test_role_wise_weekly_curriculum_training_projects_and_interview_questions():
    import curriculum

    # 1 month: 4 weeks -> Week 1 training (2 mini-projects), Weeks 2-3 projects, Week 4 full capstone
    p1 = curriculum.build_role_weekly_plan("Backend Developer (Python)", 1)
    assert len(p1) == 4
    assert p1[0]["phase"] == "training" and len(p1[0]["mini_projects"]) == 2
    assert p1[1]["phase"] == "project"
    assert p1[-1]["phase"] == "capstone"
    assert all(len(w["interview_questions"]) >= 3 for w in p1)

    # 3 months: 12 weeks -> Week 1 training (2 mini-projects), Weeks 2-11 projects, Week 12 capstone
    p3 = curriculum.build_role_weekly_plan("Full Stack Developer", 3)
    assert len(p3) == 12
    assert sum(1 for w in p3 if w["phase"] == "training") == 1
    assert len(p3[0]["mini_projects"]) == 2
    assert p3[-1]["phase"] == "capstone"

    # 4 and 6 months: 16 and 24 weeks -> Weeks 1-2 training (2 mini-projects each), then 1 project/week, final capstone
    p4 = curriculum.build_role_weekly_plan("Data Analyst", 4)
    assert len(p4) == 16
    assert [w["phase"] for w in p4[:2]] == ["training", "training"]
    assert all(len(w["mini_projects"]) == 2 for w in p4[:2])
    assert p4[-1]["phase"] == "capstone"

    p6 = curriculum.build_role_weekly_plan("Frontend Developer", 6)
    assert len(p6) == 24
    assert [w["phase"] for w in p6[:2]] == ["training", "training"]
    assert p6[-1]["phase"] == "capstone"
    assert p1[0]["title"] != p6[0]["title"]  # role-wise tasks differ by role


def test_sync_role_tasks_for_existing_student():
    import curriculum
    from datetime import date

    inserted = []
    deleted = []

    class _FakeDb:
        def __init__(self):
            self.seq = 100

        def one(self, sql, params=()):
            if "Week %%Training%%" in sql or "Week %Training%" in sql:
                return None
            if "from users where id=%s" in sql:
                return {"id": 29, "mentor_id": 42, "start_date": date(2026, 12, 7), "training_days": 180}
            if "from applications" in sql:
                return {"role_applied": "Frontend Developer", "timeline_months": 6}
            if "insert into tasks" in sql:
                self.seq += 1
                inserted.append((self.seq, params[0], params[1]))
                return {"id": self.seq}
            return None

        def run(self, sql, params=()):
            if "delete from task_assignments" in sql:
                deleted.append(params)

    made = curriculum.sync_role_tasks_for_student(29, db_mod=_FakeDb())
    assert made == 24
    assert deleted == [(29,)]
    assert "Mini-Project 1" in inserted[0][2]
    assert "Interview Questions from this Task:" in inserted[0][2]
    assert "Capstone" in inserted[-1][1]


def test_jake_resume_pdf_science_and_commerce_plus_no_html_flash(monkeypatch):
    from routes import resume
    from security import make_token
    from pypdf import PdfReader
    import io, seo

    app = Flask(__name__)
    app.config.update(SECRET_KEY="test-secret", TOKEN_HOURS=12, TZ=timezone.utc, FRONTEND_DIST=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "frontend", "dist"), SERVER_NAME="upstep.test")
    app.register_blueprint(resume.bp)

    monkeypatch.setattr("security.db.one", lambda sql, params=(): {"id": 77, "name": "Aarav", "role": "applicant", "is_active": True})
    with app.app_context():
        tok = make_token({"id": 77, "role": "applicant"})
    hdr = {"Authorization": f"Bearer {tok}"}

    c = app.test_client()
    r_sci = c.post("/api/resume/generate", json={
        "category": "cs",
        "role": "Full Stack Developer",
        "name": "Aarav Sharma",
        "location": "Pune, Maharashtra",
        "email": "aarav@gmail.com",
        "phone": "9876543210",
        "linkedin": "linkedin.com/in/aarav",
        "github": "github.com/aarav",
        "coursework": "Data Structures, DBMS, Algorithms, Operating Systems",
        "education_items": [{"school": "COEP Pune", "duration": "2022 - 2026", "degree": "B.Tech CS", "location": "Pune"}],
        "project_items": [{"title": "UpStep Tracker", "stack": "React, Python", "date": "Nov 2026", "bullets": "- Built full stack API"}],
        "skills": "Python, SQL, React",
        "skills_frameworks": "Flask, PostgreSQL",
        "skills_tools": "VS Code, GitHub",
        "experience_items": [{"company": "Acme", "duration": "May 2026", "role": "Intern", "location": "Remote", "bullets": "- Built API"}],
        "leadership_items": [{"org": "Coding Club", "duration": "2025", "title": "Lead", "location": "COEP", "bullets": "- Mentored 30 peers"}],
    }, headers=hdr)
    assert r_sci.status_code == 200 and r_sci.data.startswith(b"%PDF-")
    txt_sci = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(r_sci.data)).pages)
    assert "TECHNICAL SKILLS" in txt_sci
    assert "RELEVANT COURSEWORK" in txt_sci
    assert "COEP Pune" in txt_sci

    r_com = c.post("/api/resume/generate", json={
        "category": "commerce",
        "role": "Commerce Intern",
        "name": "Riya Joshi",
        "location": "Pune, India",
        "email": "riya@gmail.com",
        "phone": "9876543210",
        "education_items": [{"school": "BMCC Pune", "duration": "2023 - 2026", "degree": "B.Com", "location": "Pune"}],
        "project_items": [{"title": "GST Workbook", "stack": "Excel, Tally", "date": "Oct 2026", "bullets": "- Built monthly reconciliation sheet"}],
        "skills": "Accounting, Financial Analysis",
    }, headers=hdr)
    assert r_com.status_code == 200
    txt_com = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(r_com.data)).pages)
    assert "SKILLS & TOOLS" in txt_com

    # Also verify seo.py leaves <div id="root"></div> empty (no 1-second unstyled HTML flash)
    monkeypatch.setattr(seo, "_city", lambda: "Pune")
    monkeypatch.setattr(seo.services, "company", lambda: "UpStep")
    monkeypatch.setattr(seo.services, "site_url", lambda: "https://upstep.test")
    with app.app_context():
        res_home = seo.render_for("/")
        res_jobs = seo.render_for("/jobs")
    assert res_home is not None and b'<div id="root"></div>' in res_home.data
    assert res_jobs is not None and b'<div id="root"></div>' in res_jobs.data
