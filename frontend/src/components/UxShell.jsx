import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { useAuth, useSite } from '../auth'
import { Brand } from './Brand'
import { PublicDock } from './Dock'
import { ThemeToggle } from './Theme'
import { DashBadge } from './NotifyUI'

// One look for every public and intern page: soft orbs, top bar (links on desktop), bottom dock (phones), light/dark switch.
export function UxPage({ children, narrow, bare, onBack }) {
  const { user } = useAuth()
  const site = useSite()
  const nav = useNavigate()
  const loc = useLocation()
  const dash = user ? (user.role === 'applicant' ? '/me' : user.role === 'student' ? '/app' : user.role === 'member' ? '/courses/dashboard' : '/admin') : null
  return (
    <div className="gz ux">
      <div className="ux-orb o1" aria-hidden="true" /><div className="ux-orb o2" aria-hidden="true" />
      <header className="ux-top">
        <Brand />
        <nav className="ux-nav" aria-label="Site">
          <NavLink to="/" end>Home</NavLink><NavLink to="/jobs">Jobs</NavLink><NavLink to="/courses">Courses</NavLink><NavLink to="/help">Help</NavLink>
        </nav>
        <div className="ux-act">
          <ThemeToggle />
          {dash ? (
            <>
              <Link className="gz-btn ghost sm" to={dash}>Dashboard<DashBadge /></Link>
              <Link className="gz-btn blue sm ux-hide-sm" to="/apply">Apply now</Link>
            </>
          ) : (
            <>
              <Link className="gz-btn ghost sm" to="/register">Register</Link>
              <Link className="gz-btn ghost sm" to="/login">Sign in</Link>
              <Link className="gz-btn blue sm ux-hide-sm" to="/apply">Apply now</Link>
            </>
          )}
        </div>
      </header>
      <main className={`ux-main ${narrow ? 'narrow' : ''}`}>
        {loc.pathname !== '/' && (
          <div style={{ margin: '6px 0 4px' }}>
            <button type="button" className="gz-btn ghost sm" onClick={onBack || (() => (window.history.length > 1 ? nav(-1) : nav('/')))}>← Back</button>
          </div>
        )}
        {children}
      </main>
      {!bare && (() => {
        const email = (!site.contact_email || site.contact_email === 'hello@example.com') ? 'team.upstep@gmail.com' : site.contact_email
        return (
          <footer className="ux-foot">
            <a href={`mailto:${email}`}>{email}</a>
            <div className="links">
              <span>“Build real projects, ship weekly, grow with mentorship.”</span>
              <Link to="/internship-terms">Internship terms</Link>
            </div>
          </footer>
        )
      })()}
      <PublicDock />
    </div>
  )
}

// The 7 steps of the programme, in the order the intern lives them.
export const FLOW = [
  { k: 'apply', icon: '📝', t: 'Apply', d: 'Register and apply on the portal. Pick your field and how long you want to intern.' },
  { k: 'test', icon: '🧠', t: 'Online assessment', d: 'Take the test from your dashboard: 30 basic questions, 30 seconds each.' },
  { k: 'result', icon: '✅', t: 'Qualification result', d: 'Score 21 or more and you qualify for the next stage, automatically.' },
  { k: 'offer', icon: '💌', t: 'Offer letter', d: 'Your offer letter arrives the day after you qualify, on your dashboard and by email.' },
  { k: 'training', icon: '📚', t: 'Internship & mentorship', d: 'Accept the offer to open your dashboard, weekly tasks, GitHub updates and optional mentorship.' },
  { k: 'project', icon: '🚀', t: 'Real-time project', d: 'Finish training and your real-world project opens. Build it and submit your link.' },
  { k: 'cert', icon: '🏅', t: 'Completion certificate', d: 'Project approved? You get a certificate anyone can verify with a QR code.' },
]