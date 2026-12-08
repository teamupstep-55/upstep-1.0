"""Notification counts for the blue badges, plus the endpoints the phone uses to turn push on."""
from flask import Blueprint, g, jsonify, request

import db
import push
from security import auth, bad

bp = Blueprint("notify", __name__, url_prefix="/api/notify")


def _n(sql, args=()):
    try:
        return int(db.one(sql, args)["c"])
    except Exception:                                       # noqa: BLE001  (a missing table must never break the page)
        return 0


@bp.get("/counts")
@auth()
def counts():
    """How many things are waiting for this person. Chat is counted by the app itself, so it is not here."""
    u = g.user
    c = {}
    if u["role"] == "admin":
        c["class_approvals"] = _n("select count(*) c from classes where status='pending'")
        c["applications"] = _n("select count(*) c from applications where status='new'")
        c["interviews"] = _n("select count(*) c from interviews where result='pending'")
        c["review"] = _n("select count(*) c from task_assignments where status='submitted'")
    elif u["role"] == "mentor":
        c["review"] = _n("""select count(*) c from task_assignments ta join users s on s.id=ta.student_id
                            where ta.status='submitted' and s.mentor_id=%s""", (u["id"],))
    elif u["role"] == "member":
        c["enquiries"] = _n("""select count(*) c from class_enquiries e join classes k on k.id=e.class_id
                               where k.owner_user_id=%s and e.status='new'""", (u["id"],))
    c = {k: v for k, v in c.items() if v > 0}
    return jsonify(counts=c, total=sum(c.values()))


@bp.get("/push-key")
@auth()
def push_key():
    cfg = push.vapid()
    return jsonify(key=cfg[0] if cfg else "")


@bp.post("/push-subscribe")
@auth()
def push_subscribe():
    b = request.get_json(silent=True) or {}
    keys = b.get("keys") or {}
    endpoint, p256dh, auth_key = b.get("endpoint"), keys.get("p256dh"), keys.get("auth")
    if not (isinstance(endpoint, str) and endpoint.startswith("https://") and len(endpoint) < 1000 and p256dh and auth_key):
        bad("Invalid notification subscription.")
    push.save_subscription(g.user["id"], endpoint, str(p256dh)[:200], str(auth_key)[:100], request.headers.get("User-Agent", ""))
    return jsonify(ok=True)


@bp.post("/push-unsubscribe")
def push_unsubscribe():
    """No sign-in needed: it is called while signing out. The endpoint is a long private address only that phone knows."""
    endpoint = (request.get_json(silent=True) or {}).get("endpoint")
    if isinstance(endpoint, str) and endpoint.startswith("https://"):
        push.delete_subscription(endpoint)
    return jsonify(ok=True)


@bp.post("/push-test")
@auth()
def push_test():
    if not push.vapid():
        bad("Push is not set up on the server yet (VAPID keys missing).", 503)
    push.send_to_users([g.user["id"]], "UpStep notifications are on 🔔", "You will get alerts like this on your phone.", "/", wait=True)
    return jsonify(ok=True)