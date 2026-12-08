"""Phone / browser push notifications (Web Push). This is what makes the UpStep Android app buzz like WhatsApp.

Needs three settings in the environment (see gen_vapid.py): VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY, VAPID_SUBJECT.
Without them every function here quietly does nothing, so the rest of the site keeps working.
Sending never blocks a request: it runs in a background thread, and a push failure can never break chat or e-mail.
"""
import json
import os
import re
import threading

from flask import current_app

import db

_READY = False
_LOCK = threading.Lock()

# e-mails that must never become a push (codes and password links are private)
_SKIP = re.compile(r"otp|verification code|verify your|password|reset|sign.?in code", re.I)

CLASS_APPROVALS_PATH = "/admin/class-approvals"     # change here if your class approvals page uses another path


def ensure_table():
    """Create the subscriptions table the first time it is needed (no manual SQL step)."""
    global _READY
    if _READY:
        return
    with _LOCK:
        if _READY:
            return
        db.run("""create table if not exists push_subscriptions (
                    id bigint generated always as identity primary key,
                    user_id bigint not null references users(id) on delete cascade,
                    endpoint text not null unique,
                    p256dh text not null,
                    auth text not null,
                    user_agent text,
                    created_at timestamptz not null default now())""")
        db.run("create index if not exists push_subscriptions_user on push_subscriptions (user_id)")
        _READY = True


def vapid():
    pub = (os.environ.get("VAPID_PUBLIC_KEY") or "").strip()
    priv = (os.environ.get("VAPID_PRIVATE_KEY") or "").strip()
    sub = (os.environ.get("VAPID_SUBJECT") or "mailto:team.upstep@gmail.com").strip()
    return (pub, priv, sub) if pub and priv else None


def save_subscription(user_id, endpoint, p256dh, auth_key, user_agent=""):
    ensure_table()
    db.run("""insert into push_subscriptions (user_id, endpoint, p256dh, auth, user_agent) values (%s,%s,%s,%s,%s)
              on conflict (endpoint) do update set user_id=excluded.user_id, p256dh=excluded.p256dh, auth=excluded.auth,
                                                   user_agent=excluded.user_agent""",
           (user_id, endpoint, p256dh, auth_key, (user_agent or "")[:300]))


def delete_subscription(endpoint):
    ensure_table()
    db.run("delete from push_subscriptions where endpoint=%s", (endpoint,))


def _send_all(app, user_ids, payload):
    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        return
    cfg = vapid()
    if not cfg:
        return
    _pub, priv, subject = cfg
    with app.app_context():
        try:
            ensure_table()
            rows = db.q("select id, endpoint, p256dh, auth from push_subscriptions where user_id = any(%s)", (list(user_ids),))
        except Exception:                                   # noqa: BLE001
            app.logger.exception("Push: could not read subscriptions")
            return
        data = json.dumps(payload)
        for r in rows:
            try:
                webpush(subscription_info={"endpoint": r["endpoint"], "keys": {"p256dh": r["p256dh"], "auth": r["auth"]}},
                        data=data, vapid_private_key=priv, vapid_claims={"sub": subject}, ttl=86400)
            except WebPushException as e:
                code = getattr(getattr(e, "response", None), "status_code", None)
                if code in (404, 410):                      # phone uninstalled the app or revoked permission
                    db.run("delete from push_subscriptions where id=%s", (r["id"],))
                else:
                    app.logger.warning("Push failed (%s): %s", code, e)
            except Exception:                               # noqa: BLE001
                app.logger.exception("Push failed")


def send_to_users(user_ids, title, body="", url="/", tag=None, wait=False):
    """Fire-and-forget push to every device of these users. Returns False when push is not set up."""
    ids = [int(i) for i in set(user_ids or []) if i]
    if not ids or not vapid():
        return False
    payload = {"title": (title or "UpStep")[:90], "body": (body or "")[:160], "url": url or "/", "tag": tag}
    app = current_app._get_current_object()
    if wait or app.config.get("TESTING"):
        _send_all(app, ids, payload)
    else:
        threading.Thread(target=_send_all, args=(app, ids, payload), daemon=True).start()
    return True


def _home_for(role):
    return {"admin": "/admin", "mentor": "/admin", "student": "/app", "applicant": "/me", "member": "/courses/dashboard"}.get(role, "/")


def on_mail(to_email, subject, body):
    """Every e-mail the site sends to a signed-up user also becomes a push (new application, class approved, offer letter ...)."""
    try:
        if not to_email or not vapid() or _SKIP.search(subject or ""):
            return
        u = db.one("select id, role from users where lower(email)=lower(%s) and is_active", (to_email,))
        if not u:
            return
        subj = (subject or "").lower()
        url = _home_for(u["role"])
        if u["role"] == "admin":
            if "class" in subj:
                url = CLASS_APPROVALS_PATH
            elif "student registered" in subj or "application" in subj or "test update" in subj:
                url = "/admin/applications"
        lines = [ln.strip() for ln in (body or "").splitlines() if ln.strip()]
        send_to_users([u["id"]], subject, " · ".join(lines[:2]), url, tag=f"mail-{u['id']}")
    except Exception:                                       # noqa: BLE001
        current_app.logger.exception("Push for e-mail failed")


def on_chat(channel, sender, body):
    """Push a new chat message to the other people in that chat."""
    try:
        if not vapid() or channel["kind"] == "general":
            return
        ids = set()
        if channel["kind"] == "mentor" and channel.get("student_id"):
            s = db.one("select id, mentor_id from users where id=%s", (channel["student_id"],))
            if s:
                ids |= {s["id"], s["mentor_id"]}
        elif channel["kind"] == "group" and channel.get("group_id"):
            for r in db.q("select student_id as id from group_members where group_id=%s", (channel["group_id"],)):
                ids.add(r["id"])
            g_ = db.one("select mentor_id from student_groups where id=%s", (channel["group_id"],))
            if g_:
                ids.add(g_["mentor_id"])
        ids.discard(sender["id"])
        ids.discard(None)
        if not ids:
            return
        for r in db.q("select id, role from users where id = any(%s) and is_active", (list(ids),)):
            send_to_users([r["id"]], sender["name"], body, "/app/chat" if r["role"] == "student" else "/admin/chat",
                          tag=f"chat-{channel['id']}")
    except Exception:                                       # noqa: BLE001
        current_app.logger.exception("Push for chat failed")