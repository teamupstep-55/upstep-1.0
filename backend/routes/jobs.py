"""Public Remote & Pune Jobs tab (/api/jobs) + Admin curation & auto-sync/prune (/api/staff/jobs)."""
from datetime import datetime, timedelta, timezone
import json
import re
import threading
import urllib.error
import urllib.request

from flask import Blueprint, current_app, jsonify, request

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

GREENHOUSE_BOARDS = (
    ("pubmatic", "PubMatic", "pune"),
    ("druva", "Druva", "pune"),
    ("gitlab", "GitLab", "remote_india"),
)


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


def _is_url_gone(url, timeout=5):
    """Return True only when a non-LinkedIn URL explicitly returns 404/410 (job removed)."""
    if "linkedin.com" in (url or "").lower():
        return False
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "UpStep-JobsBot/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout):
            return False
    except urllib.error.HTTPError as e:
        return e.code in (404, 410)
    except Exception:
        return False


def sync_remote_jobs():
    """Fetch live Pune + Remote jobs from free public feeds, upsert new ones, and delete jobs removed from source sites."""
    added = 0
    removed = 0
    items = []
    live_by_source = {}

    # 1. Greenhouse public boards: Pune-based (PubMatic, Druva) + Remote India (GitLab)
    gh_ids = []
    gh_ok = False
    for slug, company_name, mode in GREENHOUSE_BOARDS:
        try:
            data = _fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
            gh_ok = True
            for j in (data.get("jobs") or []):
                loc = (j.get("location") or {}).get("name") or ""
                low_loc = loc.lower()
                if mode == "pune" and "pune" not in low_loc:
                    continue
                if mode == "remote_india" and not ("remote" in low_loc and "india" in low_loc):
                    continue
                title = (j.get("title") or "").strip()
                url = (j.get("absolute_url") or "").strip()
                if not (title and url.startswith("http")):
                    continue
                ext_id = f"gh:{slug}:{j.get('id')}"
                gh_ids.append(ext_id)
                jtype = "Pune" if "pune" in low_loc and "remote" not in low_loc else "Remote"
                items.append((
                    title[:160], company_name, "greenhouse",
                    _guess_category(title),
                    jtype,
                    (loc or ("Pune, India" if mode == "pune" else "Remote, India"))[:80],
                    url[:500], f"{company_name} — {loc}", ext_id,
                ))
        except Exception:
            pass
    if gh_ok and gh_ids:
        live_by_source["greenhouse"] = gh_ids

    # 2. Jobicy India-eligible Remote jobs
    try:
        jcy = _fetch_json("https://jobicy.com/api/v2/remote-jobs?count=40&geo=india")
        jcy_ids = []
        for j in (jcy.get("jobs") or []):
            title = (j.get("jobTitle") or "").strip()
            comp = (j.get("companyName") or "").strip()
            url = (j.get("url") or "").strip()
            if not (title and comp and url.startswith("http")):
                continue
            ext_id = f"jcy:{j.get('id')}"
            jcy_ids.append(ext_id)
            items.append((
                title[:160], comp[:120], "jobicy",
                _guess_category(title, " ".join(j.get("jobIndustry") or [])),
                "Remote",
                (j.get("jobGeo") or "India / Remote")[:80],
                url[:500], _strip_html(j.get("jobExcerpt") or j.get("jobDescription")), ext_id,
            ))
        if jcy_ids:
            live_by_source["jobicy"] = jcy_ids
    except Exception:
        pass

    # 3. Himalayas Remote jobs
    try:
        him = _fetch_json("https://himalayas.app/jobs/api?limit=30")
        him_ids = []
        for j in (him.get("jobs") or []):
            title = (j.get("title") or "").strip()
            comp = (j.get("companyName") or "").strip()
            url = (j.get("applicationLink") or j.get("guid") or "").strip()
            if not (title and comp and url.startswith("http")):
                continue
            ext_id = f"him:{j.get('guid') or url}"[:120]
            him_ids.append(ext_id)
            locs = ", ".join(j.get("locationRestrictions") or []) or "Worldwide Remote"
            items.append((
                title[:160], comp[:120], "himalayas",
                _guess_category(title, " ".join(j.get("categories") or [])),
                "Remote",
                locs[:80],
                url[:500], _strip_html(j.get("excerpt") or j.get("description")), ext_id,
            ))
        if him_ids:
            live_by_source["himalayas"] = him_ids
    except Exception:
        pass

    # 4. Remotive Remote jobs
    try:
        rem = _fetch_json("https://remotive.com/api/remote-jobs?limit=35")
        rem_ids = []
        for j in (rem.get("jobs") or [])[:30]:
            title = (j.get("title") or "").strip()
            comp = (j.get("company_name") or "").strip()
            url = (j.get("url") or "").strip()
            if not (title and comp and url.startswith("http")):
                continue
            ext_id = f"rem:{j.get('id')}"
            rem_ids.append(ext_id)
            items.append((
                title[:160], comp[:120], "remotive",
                _guess_category(title, f"{j.get('category', '')} {' '.join(j.get('tags') or [])}"),
                (j.get("job_type") or "Remote")[:40],
                (j.get("candidate_required_location") or "Worldwide Remote")[:80],
                url[:500], _strip_html(j.get("description")), ext_id,
            ))
        if rem_ids:
            live_by_source["remotive"] = rem_ids
    except Exception:
        pass

    # 5. Arbeitnow Remote-only jobs
    try:
        arb = _fetch_json("https://www.arbeitnow.com/api/job-board-api")
        arb_ids = []
        for j in (arb.get("data") or []):
            if not j.get("remote"):
                continue
            title = (j.get("title") or "").strip()
            comp = (j.get("company_name") or "").strip()
            url = (j.get("url") or "").strip()
            if not (title and comp and url.startswith("http")):
                continue
            ext_id = f"arb:{j.get('slug')}"
            arb_ids.append(ext_id)
            items.append((
                title[:160], comp[:120], "arbeitnow",
                _guess_category(title, " ".join(j.get("tags") or [])),
                "Remote",
                (j.get("location") or "Remote")[:80],
                url[:500], _strip_html(j.get("description")), ext_id,
            ))
            if len(arb_ids) >= 25:
                break
        if arb_ids:
            live_by_source["arbeitnow"] = arb_ids
    except Exception:
        pass

    for row in items:
        res = db.one(
            """insert into remote_jobs (title, company, source, category, job_type, location, apply_url, description, external_id, fetched_at)
               values (%s,%s,%s,%s,%s,%s,%s,%s,%s,now())
               on conflict (source, external_id) where external_id is not null
               do update set title=excluded.title, company=excluded.company, category=excluded.category,
                             job_type=excluded.job_type, location=excluded.location, apply_url=excluded.apply_url,
                             description=excluded.description, fetched_at=now(), is_active=true
               returning id""",
            row,
        )
        if res:
            added += 1

    # Auto-remove jobs that disappeared from the live source feeds
    for src, live_ids in live_by_source.items():
        gone = db.q(
            """delete from remote_jobs
               where source=%s and external_id is not null and not (external_id = any(%s))
               returning id""",
            (src, live_ids),
        ) or []
        removed += len(gone)

    # Also prune curated non-LinkedIn job links whose page explicitly returns 404/410
    curated = db.q("select id, apply_url from remote_jobs where is_active and source in ('google','curated') limit 25") or []
    for c in curated:
        if _is_url_gone(c["apply_url"]):
            db.run("delete from remote_jobs where id=%s", (c["id"],))
            removed += 1

    return {"synced": added, "removed": removed}


@bp.get("/api/jobs")
def public_jobs():
    q = (request.args.get("q") or "").strip().lower()
    cat = (request.args.get("category") or "all").strip().lower()
    src = (request.args.get("source") or "all").strip().lower()

    last = db.one("select max(fetched_at) as m from remote_jobs where external_id is not null")
    stale = (not last or not last["m"] or last["m"] < datetime.now(timezone.utc) - timedelta(hours=6))
    rows = db.q(
        """select id, title, company, source, category, job_type, location, apply_url, description, featured, fetched_at
           from remote_jobs where is_active order by featured desc, id desc limit 120"""
    ) or []
    if stale:
        if not rows:
            try:
                sync_remote_jobs()
                rows = db.q(
                    """select id, title, company, source, category, job_type, location, apply_url, description, featured, fetched_at
                       from remote_jobs where is_active order by featured desc, id desc limit 120"""
                ) or []
            except Exception:
                pass
        else:
            app_obj = current_app._get_current_object()
            def _bg():
                with app_obj.app_context():
                    try:
                        sync_remote_jobs()
                    except Exception:
                        pass
            threading.Thread(target=_bg, daemon=True, name="jobs-refresh").start()
    if cat != "all":
        rows = [r for r in rows if r["category"] == cat]
    if src == "pune":
        rows = [r for r in rows if "pune" in (r["location"] or "").lower() or (r["job_type"] or "").lower() == "pune"]
    elif src == "linkedin":
        rows = [r for r in rows if r["source"] == "linkedin"]
    elif src == "google":
        rows = [r for r in rows if r["source"] == "google"]
    elif src == "remote":
        rows = [r for r in rows if "pune" not in (r["location"] or "").lower() or "remote" in (r["location"] or "").lower()]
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
    res = sync_remote_jobs()
    return jsonify(ok=True, synced=res["synced"], removed=res["removed"])


@bp.delete("/api/staff/jobs/<int:jid>")
@auth("admin")
def admin_delete_job(jid):
    db.run("delete from remote_jobs where id=%s", (jid,))
    return jsonify(ok=True)
