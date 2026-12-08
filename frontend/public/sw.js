// UpStep service worker. Makes the site installable and fast, and shows a friendly page when offline.
// It NEVER stores /api/ calls: test questions, the 30-second timer, logins and offers must always come live from the server.
const VERSION = 'upstep-v2'
const SHELL = ['/offline.html', '/icons/icon-192.png', '/icons/icon-512.png']

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()))
})

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k)))).then(() => self.clients.claim()),
  )
})

self.addEventListener('fetch', (e) => {
  const req = e.request
  const url = new URL(req.url)
  if (req.method !== 'GET' || url.origin !== self.location.origin || url.pathname.startsWith('/api/')) return   // live data: leave to the network

  if (req.mode === 'navigate') {                         // pages: always fresh from the server, offline page if there is no connection
    e.respondWith(fetch(req).catch(() => caches.match('/offline.html')))
    return
  }
  if (url.pathname.startsWith('/assets/') || url.pathname.startsWith('/icons/')) {   // built files have unique names: cache-first is safe
    e.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => {
        if (res.ok) { const copy = res.clone(); caches.open(VERSION).then((c) => c.put(req, copy)) }
        return res
      })),
    )
  }
})

// ---- Push notifications (chat, approvals, new applications, class enquiries ...). The server sends {title, body, url, tag}.
self.addEventListener('push', (e) => {
  let d = {}
  try { d = e.data ? e.data.json() : {} } catch { d = { title: 'UpStep', body: e.data ? e.data.text() : '' } }
  e.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((wins) => {
      // the app is open and on screen: the blue badges already show it, so no pop-up
      if (wins.some((w) => w.visibilityState === 'visible')) return undefined
      return self.registration.showNotification(d.title || 'UpStep', {
        body: d.body || '',
        icon: '/icons/icon-192.png',
        badge: '/icons/favicon-32.png',
        tag: d.tag || undefined,
        renotify: Boolean(d.tag),
        data: { url: d.url || '/' },
      })
    }),
  )
})

self.addEventListener('notificationclick', (e) => {
  e.notification.close()
  const url = new URL((e.notification.data && e.notification.data.url) || '/', self.location.origin).href
  e.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((wins) => {
      const w = wins[0]
      if (w) return w.focus().then(() => (w.navigate ? w.navigate(url) : undefined)).catch(() => self.clients.openWindow(url))
      return self.clients.openWindow(url)
    }),
  )
})