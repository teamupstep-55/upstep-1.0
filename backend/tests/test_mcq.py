"""Internship journey: MCQ test (30 q, 20 s, pass 21, 2 attempts per day, 24-hour wait), offer letter, training weeks, repo per timeline, GitHub link, certificate.
Run like the other tests:  TEST_DATABASE_URL=postgresql://user:pass@localhost/dbname python -m pytest -q tests/test_mcq.py   (the database is wiped!)"""
import io
from datetime import timedelta

import pytest

from test_v2 import PDF, admin, app, client, login  # noqa: F401  (reuse the fixtures)

SWE, COMMERCE = "Software Engineer Intern", "Commerce Intern"


def apply(client, email, role=SWE, months="3"):
    data = {"name": "Test Intern", "email": email, "phone": "9876500123", "college": "COEP", "role": role, "accept_terms": "1",
            "password": "Intern1234", "resume": (io.BytesIO(PDF), "cv.pdf")}
    if months:
        data["timeline_months"] = months
    r = client.post("/api/applications", data=data, content_type="multipart/form-data")
    assert r.status_code == 201, r.json
    return db_token(email)


def db_token(email):
    import db
    return db.one("select access_token from applications where lower(email)=%s order by id desc limit 1", (email,))["access_token"]


def correct_for(qid):
    import db
    return db.one("select correct from mcq_questions where id=%s", (qid,))["correct"]


def run_attempt(client, token, right):
    """Answer every question; the first `right` correctly, the rest wrongly. Returns the final result."""
    d = client.post(f"/api/applicant/{token}/mcq/start").json
    n = 0
    while not d.get("finished"):
        q = d["question"]
        assert "correct" not in q                              # answers are never sent to the browser
        good = correct_for(q["id"])
        ans = good if n < right else next(k for k in "abcd" if k != good)
        d = client.post(f"/api/applicant/{token}/mcq/answer", json={"question_id": q["id"], "answer": ans}).json
        n += 1
    assert n == 30
    return d


def test_roles_and_apply_rules(client):
    info = client.get("/api/public/info").json
    tracks = {r["title"]: (r["track"], r["requires_test"]) for r in info["role_tracks"]}
    assert tracks[SWE] == ("cs", True) and tracks[COMMERCE] == ("commerce", True)       # both fields have their own test
    # the software-engineer role needs a valid timeline
    r = client.post("/api/applications", data={"name": "A B", "email": "nt@x.test", "phone": "9876500124", "college": "X", "role": SWE, "accept_terms": "1",
                                               "timeline_months": "2", "resume": (io.BytesIO(PDF), "cv.pdf")}, content_type="multipart/form-data")
    assert r.status_code == 400
    # a password is needed: the applicant gets a real login
    r = client.post("/api/applications", data={"name": "A B", "email": "nopw@x.test", "phone": "9876500125", "college": "X", "role": SWE, "accept_terms": "1",
                                               "timeline_months": "3", "resume": (io.BytesIO(PDF), "cv.pdf")}, content_type="multipart/form-data")
    assert r.status_code == 400


def finish_training(client, tok, weeks):
    for n in range(1, weeks + 1):
        r = client.post(f"/api/applicant/{tok}/training/complete", json={"week": n})
        assert r.status_code == 200, r.json
    return r.json


def test_pass_flow_offer_repo_submit(client, admin):
    import db
    tok = apply(client, "pass@x.test", SWE, "3")
    p = client.get(f"/api/applicant/{tok}/program").json
    assert p["stage"] == "test_open" and p["test"]["can_start"] and p["test"]["attempts_left"] == 2
    res = run_attempt(client, tok, right=21)
    assert res["passed"] and res["score"] == 21
    p = client.get(f"/api/applicant/{tok}/program").json
    assert p["stage"] == "passed" and "offer" not in p          # the offer arrives the NEXT day
    assert client.post(f"/api/applicant/{tok}/internship/start").status_code == 409
    db.run("update applications set offer_due_at = now() - interval '1 minute' where access_token=%s", (tok,))
    p = client.get(f"/api/applicant/{tok}/program").json
    assert p["stage"] == "offer_sent" and p["offer"]["months"] == 3
    assert "repo" not in p                                      # repo only after accepting
    db.run("insert into internship_repos (track,timeline_months,title,github_url) values ('cs',1,'One month','https://github.com/o/one'),('cs',3,'Three months','https://github.com/o/three')")
    assert client.post(f"/api/applicant/{tok}/internship/start").status_code == 200
    p = client.get(f"/api/applicant/{tok}/program").json
    assert p["stage"] == "training" and "repo" not in p                         # accepting starts TRAINING, the project is still locked
    assert p["training"]["total"] == 4 and p["training"]["done"] == 0 and p["training"]["weeks"][0]["state"] == "open" and p["training"]["weeks"][1]["state"] == "locked"
    assert client.post(f"/api/applicant/{tok}/internship/submit", json={"github_url": "https://github.com/me/proj"}).status_code == 409
    assert client.post(f"/api/applicant/{tok}/training/complete", json={"week": 2}).status_code == 409   # weeks go in order
    assert client.post(f"/api/applicant/{tok}/training/complete", json={"week": 1}).status_code == 200
    assert client.post(f"/api/applicant/{tok}/training/complete", json={"week": 1}).status_code == 409   # not twice
    assert client.get(f"/api/applicant/{tok}/program").json["stage"] == "training"
    for n in (2, 3):
        assert client.post(f"/api/applicant/{tok}/training/complete", json={"week": n}).json["unlocked"] is False
    assert client.post(f"/api/applicant/{tok}/training/complete", json={"week": 4}).json["unlocked"] is True
    p = client.get(f"/api/applicant/{tok}/program").json
    assert p["stage"] == "working" and p["repo"]["title"] == "Three months"   # real-time project, only THEIR timeline
    assert client.post(f"/api/applicant/{tok}/internship/submit", json={"github_url": "http://evil.example/x"}).status_code == 400
    assert client.post(f"/api/applicant/{tok}/internship/submit", json={"github_url": "https://github.com/me/proj"}).status_code == 200
    p = client.get(f"/api/applicant/{tok}/program").json
    assert p["stage"] == "submitted" and p["submission"]["github_url"] == "https://github.com/me/proj" and "certificate" not in p
    # admin asks for changes -> back to working; resubmit; approve -> completed + certificate
    sid = db.one("select id from repo_submissions where application_id=(select id from applications where access_token=%s)", (tok,))["id"]
    assert client.post(f"/api/staff/internship/submissions/{sid}/review", headers=admin, json={"status": "changes_requested", "note": "Add a README"}).status_code == 200
    assert client.get(f"/api/applicant/{tok}/program").json["stage"] == "working"
    assert client.post(f"/api/applicant/{tok}/internship/submit", json={"github_url": "https://github.com/me/proj2"}).status_code == 200
    r = client.post(f"/api/staff/internship/submissions/{sid}/review", headers=admin, json={"status": "approved"})
    assert r.status_code == 200 and r.json["cert_no"]
    p = client.get(f"/api/applicant/{tok}/program").json
    assert p["stage"] == "completed" and p["certificate"]["cert_no"] == r.json["cert_no"]
    assert client.post(f"/api/applicant/{tok}/internship/submit", json={"github_url": "https://github.com/me/proj3"}).status_code == 409
    v = client.get(f"/api/certificates/{r.json['cert_no']}").json                # public verification, name and programme only
    assert v["valid"] and v["kind"] == "intern" and v["holder"] == "Test Intern" and "email" not in v
    assert client.get(f"/api/certificates/{r.json['cert_no']}/qr.svg").status_code == 200


def test_fail_auto_rejects_and_allows_retry_after_one_day(client):
    import db
    tok = apply(client, "fail@x.test", SWE, "1")
    res1 = run_attempt(client, tok, right=18)
    assert res1["passed"] is False and res1["attempts_left"] == 1
    res = run_attempt(client, tok, right=20)                    # second failure enters 24-hour cooldown
    assert res["passed"] is False and res["score"] == 20 and res["cooldown_days"] == 1
    row = db.one("select status, pipeline, mcq_stage from applications where access_token=%s", (tok,))
    assert row["status"] == "rejected" and row["pipeline"] == "rejected" and row["mcq_stage"] == "cooldown"
    p = client.get(f"/api/applicant/{tok}/program").json
    assert p["stage"] == "cooldown" and p["rejected"] is False and p["test"]["attempts_left"] == 0 and p["test"]["retry_after"]
    assert client.post(f"/api/applicant/{tok}/mcq/start").status_code == 409
    db.run("update applications set mcq_retry_after = now() - interval '1 minute' where access_token=%s", (tok,))
    p = client.get(f"/api/applicant/{tok}/program").json
    assert p["test"]["can_start"] and p["test"]["attempts_left"] == 2
    assert run_attempt(client, tok, right=30)["passed"]


def test_server_enforces_20_seconds(client):
    import db
    tok = apply(client, "slow@x.test", SWE, "4")
    d = client.post(f"/api/applicant/{tok}/mcq/start").json
    first = d["question"]["id"]
    db.run("""update mcq_attempts set question_shown_at = now() - interval '45 seconds'
              where application_id=(select id from applications where access_token=%s) and finished_at is null""", (tok,))
    r = client.post(f"/api/applicant/{tok}/mcq/answer", json={"question_id": first, "answer": correct_for(first)}).json
    assert r.get("resync") and r["question"]["id"] != first       # too late: recorded as unanswered, next question served
    row = db.one("select answer, is_correct from mcq_answers where question_id=%s", (first,))
    assert row["answer"] is None and row["is_correct"] is False
    # closing the tab does not pause the clock: reopening resumes the SAME attempt and does not use another attempt
    again = client.post(f"/api/applicant/{tok}/mcq/start").json
    assert again["question"]["id"] == r["question"]["id"]
    assert client.get(f"/api/applicant/{tok}/program").json["test"]["attempts_used"] == 1


def test_test_is_balanced(client):
    import db
    from mcq_bank import QUOTAS
    tok = apply(client, "bal@x.test", SWE, "6")
    client.post(f"/api/applicant/{tok}/mcq/start")
    ids = db.one("select question_ids from mcq_attempts where application_id=(select id from applications where access_token=%s)", (tok,))["question_ids"]
    rows = db.q("select topic, count(*) n from mcq_questions where id = any(%s) group by topic", (ids,))
    assert {r["topic"]: r["n"] for r in rows} == QUOTAS


def test_login_dashboard_and_commerce_test(client):
    import db
    from mcq_bank import COMMERCE_QUOTAS
    data = {"name": "Com Intern", "email": "com@x.test", "phone": "9876500126", "college": "SP College", "role": COMMERCE, "accept_terms": "1",
            "timeline_months": "4", "password": "Intern1234", "resume": (io.BytesIO(PDF), "cv.pdf")}
    r = client.post("/api/applications", data=data, content_type="multipart/form-data")
    assert r.status_code == 201 and r.json["token"] and r.json["user"]["role"] == "applicant"
    me = {"Authorization": "Bearer " + r.json["token"]}
    assert client.get("/api/applicant/me/program").status_code == 401            # needs the login
    p = client.get("/api/applicant/me/program", headers=me).json
    assert p["enabled"] and p["track"] == "commerce" and p["test"]["can_start"]
    # applicants cannot open student or admin areas
    assert client.get("/api/student/dashboard", headers=me).status_code == 403
    assert client.get("/api/staff/internship", headers=me).status_code == 403
    # the test uses COMMERCE questions only, balanced by topic
    client.post("/api/applicant/me/mcq/start", headers=me)
    ids = db.one("select question_ids from mcq_attempts where application_id=(select id from applications where lower(email)='com@x.test')")["question_ids"]
    rows = db.q("select topic, track, count(*) n from mcq_questions where id = any(%s) group by topic, track", (ids,))
    assert {r_["track"] for r_ in rows} == {"commerce"} and {r_["topic"]: r_["n"] for r_ in rows} == COMMERCE_QUOTAS
    # pass -> offer next day -> start -> work link (commerce accepts Drive/Docs links, not random sites)
    d = client.get("/api/applicant/me/program", headers=me).json
    n = 0
    res = None
    while True:
        cur = client.post("/api/applicant/me/mcq/start", headers=me).json if n == 0 else res
        if cur.get("finished"):
            break
        good = correct_for(cur["question"]["id"])
        ans = good if n < 25 else next(k for k in "abcd" if k != good)
        res = client.post("/api/applicant/me/mcq/answer", headers=me, json={"question_id": cur["question"]["id"], "answer": ans}).json
        n += 1
        if res.get("finished"):
            break
    assert res["passed"] and res["score"] == 25
    db.run("update applications set offer_due_at = now() - interval '1 minute' where lower(email)='com@x.test'")
    p = client.get("/api/applicant/me/program", headers=me).json
    assert p["stage"] == "offer_sent" and p["offer"]["role"] == COMMERCE and p["offer"]["months"] == 4 and "letter" in p["offer"]
    assert client.post("/api/applicant/me/internship/start", headers=me).status_code == 200
    p = client.get("/api/applicant/me/program", headers=me).json
    assert p["stage"] == "training" and p["training"]["total"] == 4
    for n in range(1, 5):                                                      # training first, then the project opens
        assert client.post("/api/applicant/me/training/complete", headers=me, json={"week": n}).status_code == 200
    assert client.post("/api/applicant/me/internship/submit", headers=me, json={"github_url": "https://evil.example/x"}).status_code == 400
    assert client.post("/api/applicant/me/internship/submit", headers=me, json={"github_url": "https://docs.google.com/document/d/abc"}).status_code == 200


def test_existing_email_needs_its_password(client):
    apply(client, "dup@x.test", SWE, "1")
    data = {"name": "Dup", "email": "dup@x.test", "phone": "9876500127", "college": "X", "role": COMMERCE, "accept_terms": "1", "timeline_months": "1",
            "password": "Wrong1234x", "resume": (io.BytesIO(PDF), "cv.pdf")}
    assert client.post("/api/applications", data=data, content_type="multipart/form-data").status_code == 409


def test_one_month_has_two_training_weeks(client):
    import db
    tok = apply(client, "short@x.test", SWE, "1")
    run_attempt(client, tok, right=30)
    db.run("update applications set offer_due_at = now() - interval '1 minute' where access_token=%s", (tok,))
    assert client.get(f"/api/applicant/{tok}/program").json["stage"] == "offer_sent"
    assert client.post(f"/api/applicant/{tok}/internship/start").status_code == 200
    assert client.get(f"/api/applicant/{tok}/program").json["training"]["total"] == 2
    assert client.post(f"/api/applicant/{tok}/training/complete", json={"week": 1}).json["unlocked"] is False
    assert client.post(f"/api/applicant/{tok}/training/complete", json={"week": 2}).json["unlocked"] is True
    assert client.get(f"/api/applicant/{tok}/program").json["stage"] == "working"
