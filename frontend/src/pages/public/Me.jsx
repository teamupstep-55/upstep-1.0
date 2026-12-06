import { useEffect, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../../auth'
import { Brand } from '../../components/Brand'
import { ThemeToggle } from '../../components/Theme'
import { Loading, useFetch } from '../../components/ui'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'
import InstallApp from '../../components/InstallApp'
import Program, { InternWorkspace } from './Program'

const INTERN_TABS = [
  ['overview', 'Overview'],
  ['day1', 'Day 1 · GitHub Setup'],
  ['weekly', 'Weekly Tasks & GitHub'],
  ['mentor', 'Message Mentor'],
  ['submit', 'Final Submission'],
  ['help', 'Help & Support'],
]

// The applicant's / intern's own dashboard (after signing in): pre-accept uses the focused flow; post-accept opens a full-page sidebar workspace.
export default function Me() {
  usePageTitle('My dashboard')
  const { user, logout, refresh } = useAuth()
  const nav = useNavigate()
  const st = useFetch('/applicant/me/program')
  const [tab, setTab] = useState('overview')
  const [promotedTried, setPromotedTried] = useState(false)
  const d = st.data
  const inProgram = !!(d?.enabled && ['training', 'working', 'submitted', 'completed'].includes(d.stage))

  useEffect(() => {
    if (inProgram && user?.role === 'applicant' && !promotedTried) {
      setPromotedTried(true)
      refresh().catch(() => {})
    }
  }, [inProgram, user?.role, promotedTried, refresh])

  if (user?.role === 'student') return <Navigate to="/app" replace />

  if (inProgram) {
    return (
      <div className="app">
        <aside className="side">
          <Brand />
          <nav aria-label="Internship workspace">
            {INTERN_TABS.map(([k, label]) => (
              <a key={k} href={`#${k}`} className={`nl ${tab === k ? 'active' : ''}`} onClick={(e) => { e.preventDefault(); setTab(k) }}>
                {label}
              </a>
            ))}
          </nav>
          <div className="who">
            <div>
              <b>{user.name}</b>
              <span>{d.role} · {d.timeline_months} mo</span>
            </div>
            <button onClick={logout}>Sign out</button>
          </div>
        </aside>
        <header className="m-top">
          <Brand />
          <div className="row" style={{ gap: 6 }}>
            <ThemeToggle />
            <button className="btn ghost sm" onClick={logout}>Sign out</button>
          </div>
        </header>
        <main className="main">
          <div className="ux-back-row">
            <button
              type="button"
              className="btn ghost sm"
              onClick={() => (tab !== 'overview' ? setTab('overview') : (window.history.length > 1 ? nav(-1) : nav('/')))}
              aria-label="Go back"
            >
              ← Back
            </button>
            <ThemeToggle showLabel />
          </div>
          <div className="tabs ux-mob-tabs" role="tablist" aria-label="Workspace sections">
            {INTERN_TABS.map(([k, label]) => (
              <button key={k} type="button" className={`tab ${tab === k ? 'on' : ''}`} onClick={() => setTab(k)}>{label}</button>
            ))}
          </div>
          <InternWorkspace base="/applicant/me" data={d} reload={st.reload} tab={tab} setTab={setTab} />
        </main>
      </div>
    )
  }

  return (
    <UxPage narrow>
      <div className="ux-hello">
        <span className="gz-av" aria-hidden="true">{user.name[0].toUpperCase()}</span>
        <div><h1 className="ux-h2" style={{ margin: 0 }}>Hey {user.name.split(' ')[0]} 👋</h1>
          {d?.enabled && <p className="gz-muted" style={{ margin: '2px 0 0' }}>{d.track === 'cs' ? '💻' : '📊'} {d.role} · 🗓 {d.timeline_months} month{d.timeline_months > 1 ? 's' : ''}</p>}</div>
        <div className="ux-hello-act"><InstallApp /><button className="gz-btn ghost sm" onClick={logout}>Sign out</button></div>
      </div>
      {st.loading && !d ? <Loading /> : st.error ? (
        <div className="gz-card gz-test"><div style={{ fontSize: '2.6rem' }}>📝</div><h2>No application yet</h2><Link className="gz-btn blue" to="/apply">Apply now</Link></div>
      ) : d && d.enabled ? <Program base="/applicant/me" data={d} reload={st.reload} /> : null}
    </UxPage>
  )
}
