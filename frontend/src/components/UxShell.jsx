import { Link, NavLink } from 'react-router-dom'
import { useAuth, useSite } from '../auth'
import { Brand } from './Brand'
import { PublicDock } from './Dock'
import { ThemeToggle } from './Theme'

// One look for every public and intern page: soft orbs, top bar (links on desktop), bottom dock (phones), light/dark switch.
export function UxPage({ children, narrow, bare }) {
  const { user } = useAuth()
  const site = useSite()
  const dash = user ? (user.role === 'applicant' ? '/me' : user.role === 'student' ? '/app' : user.role === 'member' ? '/classes' : '/admin') : null
  return (
    <div className="gz ux">
      <div className="ux-orb o1" aria-hidden="true" /><div className="ux-orb o2" aria-hidden="true" />
      <header className="ux-top">
        <Brand />
        <nav className="ux-nav" aria-label="Site">
          <NavLink to="/" end>Home</NavLink><NavLink to="/path">Path</NavLink><NavLink to="/classes">Classes</NavLink><NavLink to="/help">Help</NavLink>
        </nav>
        <div className="ux-act">
          <ThemeToggle />
          {dash ? <Link className="gz-btn ghost sm" to={dash}>Dashboard</Link> : <Link className="gz-btn ghost sm" to="/login">Sign in</Link>}
          {!dash && <Link className="gz-btn blue sm ux-hide-sm" to="/apply">Apply now</Link>}
        </div>
      </header>
      <main className={`ux-main ${narrow ? 'narrow' : ''}`}>{children}</main>
      {!bare && (
        <footer className="ux-foot">
          <div>© {new Date().getFullYear()} {site.company_name}{site.contact_email && <> · <a href={`mailto:${site.contact_email}`}>{site.contact_email}</a></>}</div>
          <div className="links"><Link to="/terms">Terms</Link><Link to="/privacy">Privacy</Link><Link to="/refund">Refunds</Link><Link to="/internship-terms">Internship terms</Link><Link to="/classes">Pune class directory</Link></div>
        </footer>
      )}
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
  { k: 'training', icon: '📚', t: 'Training', d: 'Accept the offer and start training: weekly classes, tasks and mentor feedback.' },
  { k: 'project', icon: '🚀', t: 'Real-time project', d: 'Finish training and your real-world project opens. Build it and submit your link.' },
  { k: 'cert', icon: '🏅', t: 'Completion certificate', d: 'Project approved? You get a certificate anyone can verify with a QR code.' },
]
