"""Courses tab: course-level search for students + class (institute) self-registration and owner dashboard.

Uses the existing Class Directory tables (classes, class_courses, class_enquiries). No schema change needed:
a class owner is a normal 'member' account linked through classes.owner_user_id.
Flow: class registers -> status 'pending' -> admin approves (status 'live') -> only then the class can add courses.
"""
from flask import Blueprint, g, jsonify, request

import db
import mailer
import services
from classes_common import CATEGORIES, clean_class
from security import allow, auth, bad, client_ip

bp = Blueprint("courses", __name__, url_prefix="/api")


def _like(q):
    return "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def _int(name, default=None, lo=0, hi=10**9):
    v = request.args.get(name)
    if v in (None, ""):
        return default
    try:
        return max(lo, min(hi, int(v)))
    except ValueError:
        bad(f"{name} must be a number.")


# ======================================================================= public course search
@bp.get("/courses")
def search_courses():
    where, args = ["c.status = 'live'"], []
    q = (request.args.get("q") or "").strip()[:80]
    if q:
        like = _like(q)
        where.append("(cc.title ilike %s or c.category ilike %s or c.name ilike %s)")
        args += [like] * 3
    loc = (request.args.get("location") or "").strip()[:60]
    if loc:
        like = _like(loc)
        where.append("(c.area ilike %s or c.address ilike %s)")
        args += [like, like]
    mode = (request.args.get("mode") or "").strip().lower()
    if mode:
        modes = {"offline": ["offline", "hybrid"], "online": ["online", "hybrid"]}.get(mode)
        if not modes:
            bad("Mode must be offline or online.")
        where.append("c.mode = any(%s)")
        args.append(modes)
    lo, hi = _int("fee_min"), _int("fee_max")
    if lo is not None:
        where.append("cc.fee_max >= %s")
        args.append(lo)
    if hi is not None:
        where.append("cc.fee_min <= %s")
        args.append(hi)
    order = {
        "fee_low": "cc.fee_min asc nulls last, cc.title",
        "fee_high": "cc.fee_max desc nulls last, cc.title",
        "newest": "c.created_at desc, cc.id desc",
    }.get(request.args.get("sort"), "(c.rating_sum + 3 * 3.5)::numeric / (c.rating_count + 3) desc, cc.title")
    page = _int("page", 1, 1, 1000)
    per = _int("per_page", 18, 1, 48)
    base = f" from class_courses cc join classes c on c.id = cc.class_id where {' and '.join(where)}"
    total = db.one("select count(*) as n" + base, tuple(args))["n"]
    rows = db.q(f"""select cc.id, cc.title, cc.duration, cc.fee_min, cc.fee_max, cc.batch_timing,
                           c.slug, c.name as class_name, c.category, c.area, c.mode, c.verified, c.phone, c.whatsapp, c.rating_count,
                           case when c.rating_count > 0 then round(c.rating_sum::numeric / c.rating_count, 1) end as rating
                    {base} order by {order} limit %s offset %s""", tuple(args) + (per, (page - 1) * per))
    for r in rows:
        r["whatsapp_link"] = services.wa_link(r["whatsapp"], f"Hi, I want to know more about {r['title']} at {r['class_name']}.") if r["whatsapp"] else None
        r.pop("whatsapp", None)
    return jsonify(courses=rows, total=total, page=page, pages=max(1, -(-total // per)))


@bp.get("/courses/facets")
def course_facets():
    areas = db.q("select area as name, count(*) as n from classes where status='live' group by area order by n desc, area limit 40")
    return jsonify(areas=areas, categories=CATEGORIES)


# ======================================================================= emails
def _safe_mail(to, subject, body):
    try:
        mailer.send_mail(to, subject, body)
    except Exception:
        pass


def _email_registered(c, owner):
    """To the class owner right after registering + an alert to every admin (same as a new student registration)."""
    co, dash = services.company(), f"{services.site_url()}/courses/dashboard"
    _safe_mail(owner["email"], f"We received your class registration: {c['name']}",
               f"Hi {owner['name']},\n\n"
               f"Thank you for registering {c['name']} on {co}!\n\n"
               f"Our team will now verify your class details. You will get an email from us as soon as your class is approved.\n\n"
               f"After approval you can add your courses, fees and batch timings from your class dashboard, and students will find them on the Courses page.\n\n"
               f"Class: {c['name']}\nCategory: {c['category']}\nLocation: {c['area']}\nPhone: {c['phone']}\n\n"
               f"Your dashboard: {dash}\n\n- Team {co}")
    try:
        services._send_admin_notice(
            f"New class registered: {c['name']}",
            f"Class: {c['name']}\nCategory: {c['category']}\nLocation: {c['area']}\nMode: {c['mode']}\n"
            f"Phone: {c['phone']}\nEmail: {c['email'] or '-'}\nOwner: {owner['name']} ({owner['email']})\n"
            f"Approve or reject: {services.site_url()}/admin/class-approvals\n\n- {co}")
    except Exception:
        pass


def _email_approved(name, owner_name, to):
    co, dash = services.company(), f"{services.site_url()}/courses/dashboard"
    _safe_mail(to, f"Congratulations! {name} is now approved on {co}",
               f"Hi {owner_name},\n\n"
               f"Congratulations! 🎉 {name} has been verified and approved on {co}.\n\n"
               f"Let's grow together! Your class is now part of {co}, and students searching for courses can discover you.\n\n"
               f"What to do next:\n"
               f"- Add your courses with fees, duration and batch timings\n"
               f"- Keep your contact details up to date\n"
               f"- Reply quickly to student enquiries from your dashboard\n\n"
               f"Open your class dashboard: {dash}\n\n"
               f"Welcome aboard, and all the best!\n- Team {co}")


def _email_rejected(name, owner_name, to):
    co = services.company()
    _safe_mail(to, f"Update on your class registration: {name}",
               f"Hi {owner_name},\n\n"
               f"Thank you for registering {name} on {co}. After review, we could not approve this listing right now.\n\n"
               f"If you think this is a mistake or want to share more details, just reply to this email.\n\n- Team {co}")


# ======================================================================= class owner (member account)
def _mine():
    return db.one("select * from classes where owner_user_id=%s order by id limit 1", (g.user["id"],))


def _payload(c):
    if not c:
        return {"class": None, "courses": [], "enquiries": [], "categories": CATEGORIES}
    keep = ("id", "slug", "name", "category", "area", "address", "phone", "whatsapp", "email", "website", "mode", "description",
            "verified", "status", "rating_count", "created_at")
    out = {k: c[k] for k in keep}
    out["rating"] = round(c["rating_sum"] / c["rating_count"], 1) if c["rating_count"] else None
    courses = db.q("select id, title, duration, fee_min, fee_max, batch_timing from class_courses where class_id=%s order by sort_order, id", (c["id"],))
    enq = db.q("select id, name, phone, message, status, created_at from class_enquiries where class_id=%s order by id desc limit 100", (c["id"],))
    return {"class": out, "courses": courses, "enquiries": enq, "categories": CATEGORIES}


@bp.get("/my-class")
@auth("member")
def my_class():
    return jsonify(_payload(_mine()))


@bp.post("/my-class")
@auth("member")
def register_class():
    if _mine():
        bad("You have already registered a class. Open your class dashboard to edit it.", 409)
    if not allow(f"classreg:{client_ip()}", 5, 3600):
        bad("Too many registrations from this connection. Please try again later.", 429)
    b = request.get_json(silent=True) or {}
    if not b.get("accept_terms"):
        bad("Please accept the Terms of Use and Privacy Policy to continue.")
    f = clean_class(b)
    # Every new class waits for admin approval. Courses can be added only after approval.
    slug = services.unique_class_slug(f["name"], f["area"])
    row = db.one("""insert into classes (slug,name,category,area,address,phone,whatsapp,email,website,mode,description,status,source,owner_user_id)
                    values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'pending','submission',%s) returning id""",
                 (slug, f["name"], f["category"], f["area"], f["address"], f["phone"], f["whatsapp"], f["email"] or g.user["email"],
                  f["website"], f["mode"], f["description"], g.user["id"]))
    services.record_consent(("terms", "privacy"), "class_submission", g.user["id"], g.user["email"], client_ip())
    services.log_auto("class_registered", f"{f['name']} registered by user #{g.user['id']}, waiting for approval", "class", row["id"])
    _email_registered({**f, "email": f["email"] or g.user["email"]}, g.user)
    return jsonify(_payload(_mine())), 201


@bp.put("/my-class")
@auth("member")
def update_my_class():
    c = _mine() or bad("Register your class first.", 404)
    b = request.get_json(silent=True) or {}
    b = {k: v for k, v in b.items() if k in ("name", "category", "area", "address", "phone", "whatsapp", "email", "website", "mode", "description")}
    f = clean_class(b, partial=True)
    if f:
        sets = ", ".join(f"{k}=%s" for k in f)
        db.run(f"update classes set {sets}, updated_at=now() where id=%s", tuple(f.values()) + (c["id"],))
    return jsonify(_payload(_mine()))


@bp.put("/my-class/courses")
@auth("member")
def update_my_courses():
    c = _mine() or bad("Register your class first.", 404)
    if c["status"] != "live":
        bad("Your class is waiting for admin approval. You can add courses once it is approved.", 403)
    courses = services.clean_courses((request.get_json(silent=True) or {}).get("courses"))
    with db.tx() as t:
        services.replace_courses(t, c["id"], courses)
    return jsonify(_payload(_mine()))


@bp.post("/my-class/enquiries/<int:eid>/contacted")
@auth("member")
def my_enquiry_contacted(eid):
    c = _mine() or bad("Register your class first.", 404)
    db.run("update class_enquiries set status='contacted', contacted_at=now() where id=%s and class_id=%s and status='new'", (eid, c["id"]))
    return jsonify(_payload(c))


# ======================================================================= admin: approve / reject class registrations
@bp.get("/staff/class-requests")
@auth("admin")
def class_requests():
    status = request.args.get("status") or "pending"
    if status not in ("pending", "live", "hidden"):
        bad("Invalid status.")
    rows = db.q("""select c.id, c.name, c.category, c.area, c.address, c.phone, c.whatsapp, c.email, c.website, c.mode, c.description,
                          c.status, c.created_at, u.name as owner_name, u.email as owner_email,
                          (select count(*) from class_courses where class_id=c.id) as courses
                   from classes c join users u on u.id = c.owner_user_id
                   where c.status=%s order by c.id desc limit 200""", (status,))
    return jsonify(classes=rows)


def _decide(cid, status, send):
    c = db.one("""select c.id, c.name, c.status, u.name as owner_name, u.email as owner_email
                  from classes c join users u on u.id=c.owner_user_id where c.id=%s""", (cid,))
    if not c:
        bad("Class not found.", 404)
    if c["status"] == status:
        return jsonify(ok=True)                       # clicking twice does not send the email twice
    db.run("update classes set status=%s, updated_at=now() where id=%s", (status, cid))
    services.log_auto(f"class_{status}", f"{c['name']} set to {status} by admin #{g.user['id']}", "class", cid)
    send(c["name"], c["owner_name"], c["owner_email"])
    return jsonify(ok=True)


@bp.post("/staff/class-requests/<int:cid>/approve")
@auth("admin")
def approve_class(cid):
    return _decide(cid, "live", _email_approved)


@bp.post("/staff/class-requests/<int:cid>/reject")
@auth("admin")
def reject_class(cid):
    return _decide(cid, "hidden", _email_rejected)