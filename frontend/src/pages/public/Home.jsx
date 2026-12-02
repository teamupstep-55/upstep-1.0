import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useSite } from '../../auth'
import { usePageTitle } from '../../components/Public'
import { FLOW, UxPage } from '../../components/UxShell'

const CLASSES = [
  ['c', 'Coding classes', ['Web development with React', 'Python and Flask', 'Databases and SQL', 'Git and teamwork on GitHub']],
  ['s', 'Soft-skill classes', ['Clear speaking and writing', 'Email and meeting etiquette', 'Teamwork and feedback', 'Time management']],
  ['i', 'Interview readiness', ['Mock interviews with feedback', 'Resume building sessions', 'LinkedIn profile review', 'Common HR questions']],
]
const FIELDS = [
  ['💻', 'Computer Science / IT', 'Software Engineer Intern', 'Frontend, backend, databases and AI basics.'],
  ['📊', 'Commerce', 'Commerce Intern', 'Accounts, finance, business and Excel basics.'],
]

function useCount(n) {
  const [v, setV] = useState(0)
  useEffect(() => {
    const t0 = performance.now(); let id
    const f = (t) => { const p = Math.min(1, (t - t0) / 900); setV(Math.round(n * (1 - Math.pow(1 - p, 3)))); if (p < 1) id = requestAnimationFrame(f) }
    id = requestAnimationFrame(f)
    return () => cancelAnimationFrame(id)
  }, [n])
  return v
}
const Stat = ({ n, label }) => <div className="ux-stat"><b>{useCount(n)}</b><span>{label}</span></div>

export default function Home() {
  const site = useSite()
  usePageTitle('')
  const [f, setF] = useState('all')
  return (
    <UxPage>
      <section aria-label="Home">
        <span className="pill"><i />Applications open</span>
        <h1 className="ux-h1">Take the test. Train. Ship a <span>real project.</span></h1>
        <p className="ux-lead">{site.company_name} takes you from application to a completion certificate: an online assessment, an offer letter, guided training and a real-world project.</p>
        <div className="ux-row" style={{ maxWidth: 420 }}><Link className="gz-btn blue" to="/apply">Apply now</Link><Link className="gz-btn ghost" to="/path">See the path</Link></div>
        <div className="ux-stats" style={{ maxWidth: 520 }}><Stat n={30} label="questions, 30 s each" /><Stat n={1} label="day to your offer" /><Stat n={1} label="real project" /></div>
        <div className="ux-sw">
          <div className="ux-wc"><small>Online</small><h3>Assessment</h3><p>Take the test from your dashboard. 21 out of 30 qualifies you.</p></div>
          <div className="ux-wc"><small>Next day</small><h3>Offer letter</h3><p>Qualify today, get your offer letter tomorrow.</p></div>
          <div className="ux-wc"><small>Mentor</small><h3>Guided training</h3><p>Weekly classes and tasks with written feedback.</p></div>
          <div className="ux-wc"><small>Real work</small><h3>Live project</h3><p>Build a real-world project and push it to GitHub.</p></div>
        </div>
      </section>

      <section id="fields" aria-label="Internships">
        <h2 className="ux-h2">Pick your field</h2>
        <p className="ux-lead">Two internships, each with its own test and its own project.</p>
        <div className="ux-grid">
          {FIELDS.map(([i, t, role, d]) => (
            <Link key={t} to="/apply" className="ux-k" style={{ textDecoration: 'none', color: 'inherit' }}>
              <div style={{ fontSize: 30 }}>{i}</div><h3>{t}</h3><p className="ux-lead" style={{ fontSize: 14 }}>{role}. {d}</p>
              <span className="ux-grad" style={{ fontWeight: 700 }}>Apply →</span>
            </Link>
          ))}
        </div>
      </section>

      <section id="how" aria-label="How it works">
        <h2 className="ux-h2">Application and selection</h2>
        <p className="ux-lead">Seven steps, all from your dashboard.</p>
        <ol className="ux-flow wide">
          {FLOW.map((s, i) => <li key={s.k}><span className="dot" aria-hidden="true">{s.icon}</span><div className="tx"><small>Step {i + 1}</small><h3>{s.t}</h3><p>{s.d}</p></div></li>)}
        </ol>
      </section>

      <section id="classes" aria-label="Classes">
        <h2 className="ux-h2">Classes</h2>
        <p className="ux-lead">Each one shows on your calendar with a join link.</p>
        <div className="ux-chips">
          {[['all', 'All'], ['c', 'Coding'], ['s', 'Soft skills'], ['i', 'Interviews']].map(([k, l]) => <button key={k} type="button" className={`ux-chip ${f === k ? 'on' : ''}`} aria-pressed={f === k} onClick={() => setF(k)}>{l}</button>)}
        </div>
        <div className="ux-grid">{CLASSES.map(([k, t, items]) => <div key={k} className={`ux-k ${f !== 'all' && f !== k ? 'h' : ''}`}><h3>{t}</h3><ul>{items.map((x) => <li key={x}>{x}</li>)}</ul></div>)}</div>
        <p className="ux-lead" style={{ marginTop: 14 }}>Looking for classes in Pune? <Link to="/classes">Search the class directory</Link>.</p>
      </section>

      <div className="ux-cta">
        <div><h2>Ready to start?</h2><p>Applying takes about three minutes. Keep your resume ready as a PDF or Word file.</p></div>
        <Link className="gz-btn" to="/apply">Apply now</Link>
      </div>
    </UxPage>
  )
}
