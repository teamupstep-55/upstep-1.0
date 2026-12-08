import { useEffect, useState } from 'react'
import { api, tokenStore } from '../api'
import { useAuth } from '../auth'
import './notify.css'

/* ------------------------------------------------------------------ blue count badges
   One shared poll for the whole app: the server says how many things wait for this person
   (class approvals, new applications, class enquiries ...). Chat is counted separately by App.jsx. */
const POLL_MS = 20000
let state = { counts: {}, total: 0 }
const listeners = new Set()
let timer = null

// which page each count belongs to (admin menu paths). Change a path here if you rename a page.
export const PATH_KEY = {
  '/admin/class-approvals': 'class_approvals',
  '/admin/applications': 'applications',
  '/admin/interviews': 'interviews',
  '/admin/review': 'review',
}
export const badgeFor = (path, counts) => (PATH_KEY[path] ? counts[PATH_KEY[path]] || 0 : 0)

async function refresh() {
  if (!tokenStore.get()) { set({ counts: {}, total: 0 }); return }
  try { set(await api('/notify/counts')) } catch { /* offline or signed out: keep the last numbers */ }
}
function set(next) {
  state = { counts: next.counts || {}, total: next.total || 0 }
  listeners.forEach((fn) => fn(state))
  try { if (navigator.setAppBadge) (state.total > 0 ? navigator.setAppBadge(state.total) : navigator.clearAppBadge()).catch(() => {}) } catch { /* not supported */ }
}
const onVisible = () => { if (document.visibilityState === 'visible') refresh() }
function start() {
  refresh()
  timer = setInterval(() => { if (document.visibilityState === 'visible') refresh() }, POLL_MS)
  document.addEventListener('visibilitychange', onVisible)
}
function stop() { clearInterval(timer); timer = null; document.removeEventListener('visibilitychange', onVisible) }

export function useNotify() {
  const { user } = useAuth()
  const [s, setS] = useState(state)
  useEffect(() => {
    if (!user) return undefined
    listeners.add(setS)
    if (listeners.size === 1) start(); else setS(state)
    return () => { listeners.delete(setS); if (!listeners.size) stop() }
  }, [user?.id])           // eslint-disable-line react-hooks/exhaustive-deps
  return user ? s.counts : {}
}

export function NavBadge({ n, sm, dock }) {
  if (!n || n < 1) return null
  return <span className={`nb ${sm ? 'sm' : ''} ${dock ? 'dock' : ''}`} aria-label={`${n} new`}>{n > 99 ? '99+' : n}</span>
}

/* Top bar "Dashboard" button: everything waiting for you, added up (class owners see new enquiries, admins see approvals). */
export function DashBadge() {
  const counts = useNotify()
  return <NavBadge sm n={Object.values(counts).reduce((a, b) => a + b, 0)} />
}

/* ------------------------------------------------------------------ phone notifications (Web Push)
   Works in the browser and in the Android app. Asks once, only after a tap, like WhatsApp. */
const supported = () => typeof window !== 'undefined' && 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window
const b64ToBytes = (s) => {
  const pad = '='.repeat((4 - (s.length % 4)) % 4)
  const raw = atob((s + pad).replace(/-/g, '+').replace(/_/g, '/'))
  return Uint8Array.from([...raw].map((c) => c.charCodeAt(0)))
}

export async function enablePush() {
  if (!supported()) return 'unsupported'
  const reg = await navigator.serviceWorker.ready
  const { key } = await api('/notify/push-key')
  if (!key) return 'not-configured'
  let sub = await reg.pushManager.getSubscription()
  if (!sub) sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64ToBytes(key) })
  await api('/notify/push-subscribe', { method: 'POST', body: sub.toJSON() })
  return 'on'
}

const DISMISS = 'upstep_push_dismissed'

export function PushPrompt() {
  const { user } = useAuth()
  const [ask, setAsk] = useState(false)
  const uid = user?.id

  // signed in: if the person already allowed notifications, quietly link this phone to this account; otherwise show the banner
  useEffect(() => {
    if (!uid || !supported() || !import.meta.env.PROD) return
    if (Notification.permission === 'granted') { enablePush().catch(() => {}); return }
    let dismissed = false
    try { dismissed = localStorage.getItem(DISMISS) === '1' } catch { /* private mode */ }
    if (Notification.permission === 'default' && !dismissed) setAsk(true)
  }, [uid])

  // signed out: stop sending this account's alerts to this phone
  useEffect(() => {
    if (uid || !supported()) return
    navigator.serviceWorker.ready.then((reg) => reg.pushManager.getSubscription()).then((sub) => {
      if (sub) api('/notify/push-unsubscribe', { method: 'POST', body: { endpoint: sub.endpoint } }).catch(() => {})
    }).catch(() => {})
  }, [uid])

  if (!ask || !uid) return null
  const close = () => { setAsk(false); try { localStorage.setItem(DISMISS, '1') } catch { /* private mode */ } }
  const turnOn = async () => {
    try {
      const p = await Notification.requestPermission()
      if (p === 'granted') await enablePush()
    } catch { /* ignore */ }
    setAsk(false)
  }
  return (
    <div className="np-bar" role="dialog" aria-label="Notifications">
      <span>🔔 Get alerts on your phone for chats and approvals</span>
      <button type="button" className="go" onClick={turnOn}>Turn on</button>
      <button type="button" className="no" onClick={close} aria-label="Not now">Not now</button>
    </div>
  )
}