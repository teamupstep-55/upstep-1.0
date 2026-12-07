"""Public Remote Jobs tab (/api/jobs) + Admin job curation & sync (/api/staff/jobs)."""
from datetime import datetime, timedelta, timezone
import json
import re
import urllib.request

from flask import Blueprint, jsonify, request

import db
from security import auth, bad, text

bp = Blueprint("jobs", __name__)

CATEGORIES = {
    "software": ("software", "full stack", "fullstack", "engineer", "developer", "sde", "swe"),
    "frontend": ("frontend", "front-end", "react", "vue", "angular", "css", "javascript", "typescript"),
    "python": ("python", "django", "flask", "fastapi", "backend", "back-end"),
    "data": ("data analyst", "analytics", "sql", "bi ", "power bi", "tableau", "machine learning", "data scien"),
    "uiux": ("ui/ux", "ux", "ui ", "product design", "figma", "designer"),
    "marketing": ("marketing", "seo", "growth", "content", "social media", "sem"),
    "hr": ("hr", "human resources", "recruit", "talent", "operations", "ops"),
}


def _guess_category(title, tags=""):
    blob = f"{title} {tags}".lower()
    for cat, kws in CATEGORIES.items():
        if any(kw in blob for kw in kws):
            return cat
    return "software"


def _strip_html(raw):
    clean = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", clean).strip()[:280]


def _fetch_json(url, timeout=8):
    req = urllib.request.Request(url, headers={"User-Agent": "UpStep-JobsBot/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def sync_remote_jobs():
    """Fetch remote-only jobs from Remotive and Arbeitnow and cache them in remote_jobs."""
    added = 0
    items = []
    try:
        rem = _fetch_json("https://remotive.com/api/remote-jobs?limit=40")
        for j in (rem.get("jobs") or [])[:35]:
            title = (j.get("title") or "").strip()
            comp = (j.get("company_name") or "").strip()
            url = (j.get("url") or "").strip()
            if not (title and comp and url.startswith("http")):
                continue
            items.append((
                title[:160], comp[:120], "remotive",
                _guess_category(title, f"{j.get('category', '')} {' '.join(j.get('tags') or [])}"),
                (j.get("job_type") or "Remote")[:40],
                (j.get("candidate_required_location") or "Worldwide Remote")[:80],
                url[:500], _strip_html(j.get("description")), f"rem:{j.get('id')}",
            ))
    except Exception:
        pass

    try:
        arb = _fetch_json("https://www.arbeitnow.com/api/job-board-api")
        for j in (arb.get("data") or []):
            if not j.get("remote"):
                continue
            title = (j.get("title") or "").strip()
            comp = (j.get("company_name") or "").strip()
            url = (j.get("url") or "").strip()
            if not (title and comp and url.startswith("http")):
                continue
            items.append((
                title[:160], comp[:120], "arbeitnow",
                _guess_category(title, " ".join(j.get("tags") or [])),
                "Remote",
                (j.get("location") or "Remote")[:80],
                url[:500], _strip_html(j.get("description")), f"arb:{j.get('slug')}",
            ))
            if len(items) >= 60:
                break
    except Exception:
        pass

    for row in items:
        res = db.one(
            """insert into remote_jobs (title, company, source, category, job_type, location, apply_url, description, external_id, fetched_at)
               values (%s,%s,%s,%s,%s,%s,%s,%s,%s,now())
               on conflict (source, external_id) where external_id is not null
               do update set title=excluded.title, company=excluded.company, category=excluded.category,
                             location=excluded.location, apply_url=excluded.apply_url, description=excluded.description,
                             fetched_at=now(), is_active=true
               returning id""",
            row,
        )
        if res:
            added += 1
    return added


@bp.get("/api/jobs")
def public_jobs():
    q = (request.args.get("q") or "").strip().lower()
    cat = (request.args.get("category") or "all").strip().lower()
    src = (request.args.get("source") or "all").strip().lower()

    last = db.one("select max(fetched_at) as m from remote_jobs where source in ('remotive','arbeitnow')")
    stale = (not last or not last["m"] or last["m"] < datetime.now(timezone.utc) - timedelta(hours=6))
    if stale:
        try:
            sync_remote_jobs()
        except Exception:
            pass

    rows = db.q(
        """select id, title, company, source, category, job_type, location, apply_url, description, featured, fetched_at
           from remote_jobs where is_active order by featured desc, id desc limit 100"""
    ) or []
    if cat != "all":
        rows = [r for r in rows if r["category"] == cat]
    if src == "linkedin":
        rows = [r for r in rows if r["source"] == "linkedin"]
    elif src == "google":
        rows = [r for r in rows if r["source"] == "google"]
    elif src == "remote":
        rows = [r for r in rows if r["source"] in ("remotive", "arbeitnow", "curated")]
    if q:
        rows = [r for r in rows if q in f"{r['title']} {r['company']} {r['description'] or ''} {r['location']}".lower()]
    return jsonify(jobs=rows, last_synced=last["m"] if last else None)


@bp.get("/api/staff/jobs")
@auth("admin")
def admin_list_jobs():
    rows = db.q("select * from remote_jobs where is_active order by featured desc, id desc limit 150") or []
    return jsonify(jobs=rows)


@bp.post("/api/staff/jobs")
@auth("admin")
def admin_add_job():
    b = request.get_json(silent=True) or {}
    title = text(b, "title", 160, True, "Job title")
    company = text(b, "company", 120, True, "Company")
    apply_url = text(b, "apply_url", 500, True, "Job / post link")
    if not apply_url.lower().startswith(("http://", "https://")):
        bad("Job link must start with http:// or https://")
    source = (b.get("source") or "linkedin").strip().lower()
    if source not in ("linkedin", "google", "curated"):
        source = "curated"
    category = (b.get("category") or "software").strip().lower()
    if category not in ("software", "frontend", "python", "data", "uiux", "marketing", "hr"):
        category = "software"
    location = text(b, "location", 80) or "Remote"
    desc = text(b, "description", 400)
    featured = bool(b.get("featured", True))
    row = db.one(
        """insert into remote_jobs (title, company, source, category, job_type, location, apply_url, description, featured)
           values (%s,%s,%s,%s,'Remote',%s,%s,%s,%s) returning *""",
        (title, company, source, category, location, apply_url, desc or None, featured),
    )
    return jsonify(job=row), 201


@bp.post("/api/staff/jobs/sync")
@auth("admin")
def admin_sync_jobs():
    added = sync_remote_jobs()
    return jsonify(ok=True, synced=added)


@bp.delete("/api/staff/jobs/<int:jid>")
@auth("admin")
def admin_delete_job(jid):
    db.run("delete from remote_jobs where id=%s", (jid,))
    return jsonify(ok=True)
