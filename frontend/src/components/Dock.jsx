import { useEffect, useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { useAuth } from '../auth'
import { NavBadge, badgeFor, useNotify } from './NotifyUI'

/* Mobile bottom dock (UI only). Shown below 820px, hidden on desktop by app-theme.css. */
const P = {
  home: <path d="M3 11l9-8 9 8v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" />,
  path: <path d="M4 20c0-6 8-4 8-10s8-4 8-6M4 20h.01M20 4h.01" />,
  plus: <path d="M12 5v14M5 12h14" />,
  case: <><rect x="3" y="7" width="18" height="13" rx="2" /><path d="M9 7V4h6v3" /></>,
  cal: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M8 3v4M16 3v4M3 10h18" /></>,
  info: <><circle cx="12" cy="12" r="9" /><path d="M12 11v6M12 7.5v.01" /></>,
  user: <><circle cx="12" cy="8" r="4" /><path d="M4 21c1-4 4-6 8-6s7 2 8 6" /></>,
  tasks: <path d="M9 6h11M9 12h11M9 18h11M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2" />,
  chat: <path d="M4 5h16v11H9l-5 4z" />,
  team: <><circle cx="9" cy="8" r="3.5" /><path d="M2 20c.7-3.5 3-5 7-5s6.3 1.5 7 5M17 5a3.5 3.5 0 0 1 0 7M18 15c2.5.5 3.7 2 4 5" /></>,
  check: <><circle cx="12" cy="12" r="9" /><path d="M8 12.5l3 3 5-6" /></>,
  book: <><path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z" /><path d="M4 19V5M8 7h7" /></>,
  more: <><circle cx="5" cy="12" r="1.2" /><circle cx="12" cy="12" r="1.2" /><circle cx="19" cy="12" r="1.2" /></>,
}
const Ico = ({ n }) => (
  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{P[n] || P.more}</svg>
)

export function Dock({ items, active }) {
  return (
    <nav className={`dock ${active < 0 ? 'none' : ''}`} style={{ '--i': Math.max(active, 0) }} aria-label="Main">
      <div className="dk-bub" aria-hidden="true"><i /></div>
      {items.map((it, k) => {
        const cur = k === active ? 'page' : undefined
        const body = (
          <>
            <Ico n={it.icon} />
            <span>{it.label}</span>
            {it.badge > 0 && <b className="ux-wa-dock">{it.badge}</b>}
          </>
        )
        return it.to
          ? <Link key={it.label} to={it.to} className={`dk-t ${k === active ? 'on' : ''}`} aria-current={cur} onClick={it.onClick}>{body}</Link>
          : <button key={it.label} type="button" className={`dk-t ${k === active ? 'on' : ''}`} aria-current={cur} onClick={it.onClick}>{body}</button>
      })}
    </nav>
  )
}

/* Public pages: Home, Path, Apply, Classes, Help (same five tabs as the mobile demo). Sign in / Dashboard live in the top bar. */
export function PublicDock() {
  const { pathname } = useLocation()
  const items = [
    { to: '/', label: 'Home', icon: 'home', onClick: () => window.scrollTo({ top: 0, behavior: 'smooth' }) },
    { to: '/jobs', label: 'Jobs', icon: 'case' },
    { to: '/courses', label: 'Courses', icon: 'book' },
    { to: '/apply', label: 'Apply', icon: 'plus' },
    { to: '/help', label: 'Help', icon: 'info' },
  ]
  let active = -1
  if (pathname === '/') active = 0
  else if (pathname.startsWith('/jobs')) active = 1
  else if (pathname.startsWith('/courses')) active = 2
  else if (pathname.startsWith('/apply')) active = 3
  else if (pathname.startsWith('/help')) active = 4
  return <Dock items={items} active={active} />
}

/* Intern + staff shell: 4 main pages + "More" sheet with every page and sign out */
export function AppDock({ links, student, chatUnread = 0 }) {
  const { user, logout } = useAuth()
  const nc = useNotify()
  const { pathname } = useLocation()
  const [open, setOpen] = useState(false)
  useEffect(() => setOpen(false), [pathname])
  const main = student
    ? [['/app', 'Home', 'home', true], ['/app/tasks', 'Tasks', 'tasks'], ['/app/project', 'Project', 'case'], ['/app/chat', 'Chat', 'chat']]
    : user.role === 'mentor'
      ? [['/admin', 'Overview', 'home', true], ['/admin/students', 'Students', 'team'], ['/admin/review', 'Review', 'check'], ['/admin/chat', 'Chat', 'chat']]
      : [['/admin', 'Overview', 'home', true], ['/admin/applications', 'Apply', 'plus'], ['/admin/students', 'Students', 'team'], ['/admin/chat', 'Chat', 'chat']]
  const hit = main.findIndex(([to, , , end]) => (end ? pathname === to : pathname === to || pathname.startsWith(`${to}/`)))
  const active = open ? 4 : hit < 0 ? 4 : hit
    const items = [
    ...main.map(([to, label, icon]) => ({ to, label, icon, badge: icon === 'chat' ? chatUnread : badgeFor(to, nc) })),
    { label: 'More', icon: 'more', badge: links.filter((l) => !main.some(([to]) => to === l.to)).reduce((a, l) => a + badgeFor(l.to, nc), 0), onClick: () => setOpen((o) => !o) },
  ]
  return (
    <>
      {open && (
        <div className="sheet-ov" onClick={() => setOpen(false)}>
          <div className="sheet" role="dialog" aria-label="All pages" onClick={(e) => e.stopPropagation()}>
            <div className="sheet-h"><b>{user.name}</b><span>{user.role === 'student' ? 'Student' : user.role === 'mentor' ? 'Mentor' : 'Admin'}</span></div>
            <div className="sheet-g">
              {links.map((l) => <NavLink key={l.to} to={l.to} end={l.end} className={({ isActive }) => `sheet-l ${isActive ? 'on' : ''}`}><span>{l.label}</span><NavBadge n={badgeFor(l.to, nc)} /></NavLink>)}
            </div>
            <button className="btn ghost" style={{ width: '100%' }} onClick={logout}>Sign out</button>
          </div>
        </div>
      )}
      <Dock items={items} active={active} />
    </>
  )
}