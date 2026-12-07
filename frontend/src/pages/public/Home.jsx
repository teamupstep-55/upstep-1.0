import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth, useSite } from '../../auth'
import { usePageTitle } from '../../components/Public'
import { FLOW, UxPage } from '../../components/UxShell'
import { ReviewSection } from './Reviews'

const MENTORSHIP_TRACKS = [
  ['tech', 'Python', 'Core syntax, OOP, automation, APIs and clean problem solving.'],
  ['tech', 'SQL', 'Database design, complex joins, indexing and analytics queries.'],
  ['tech', 'Software Engineer', 'Full-stack architecture, Git workflows, testing and live deployment.'],
  ['growth', 'Marketing', 'Campaign strategy, SEO, content funnels and measurable growth.'],
  ['growth', 'Data Analyst', 'Data cleaning, SQL & spreadsheet modelling, dashboards and insights.'],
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
  const { user } = useAuth()
  usePageTitle('')
  const [mFilter, setMFilter] = useState('all')
  return (
    <UxPage>
      <section aria-label="Home">
        <span className="pill"><i />Applications open</span>
        <h1 className="ux-h1">Take the test. Train. Ship a <span>real project.</span></h1>
        <p className="ux-lead">{site.company_name} takes you from application to a completion certificate: an online assessment, an offer letter, optional mentorship and a real-world project.</p>
        <div className="ux-row" style={{ maxWidth: 560, gap: 10, flexWrap: 'wrap' }}>
          <Link className="gz-btn blue" to="/apply">Apply now</Link>
          {!user && <Link className="gz-btn ghost" to="/register">Register</Link>}
          <Link className="gz-btn ghost" to="/resume">Build &amp; check resume</Link>
        </div>
        <div className="ux-stats" style={{ maxWidth: 520 }}><Stat n={30} label="questions, 30 s each" /><Stat n={1} label="day to your offer" /><Stat n={1} label="real project" /></div>
        <div className="ux-sw">
          <div className="ux-wc"><small>Online</small><h3>Assessment</h3><p>Take the test from your dashboard. 21 out of 30 qualifies you.</p></div>
          <div className="ux-wc"><small>Optional</small><h3>Offer letter</h3><p>Qualify and get shortlisted with your official Offer Letter PDF.</p></div>
          <div className="ux-wc"><small>Mentor</small><h3>Guided support</h3><p>Optional 1-on-1 mentorship and daily check-ins when you want it.</p></div>
          <div className="ux-wc"><small>Real work</small><h3>Live project</h3><p>Build a real-world project and push it to GitHub.</p></div>
        </div>
      </section>

      <section id="how" aria-label="How it works">
        <h2 className="ux-h2">Application and selection</h2>
        <p className="ux-lead">Seven steps, all from your dashboard.</p>
        <ol className="ux-step-flow">
          {FLOW.map((s, i) => (
            <li key={s.k} className={`ux-sf-item sf-${(i % 7) + 1}`}>
              <div className="ux-sf-copy">
                <div className="ux-sf-head">
                  <span className="ux-sf-ico" aria-hidden="true">{s.icon}</span>
                  <h3>{s.t}</h3>
                </div>
                <p>{s.d}</p>
              </div>
              <div className="ux-sf-rail" aria-hidden="true">
                <div className="ux-sf-arc">
                  <div className="ux-sf-circle">
                    <small>STEP</small>
                    <b>{String(i + 1).padStart(2, '0')}</b>
                  </div>
                </div>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section id="mentorship" aria-label="Mentorship tracks">
        <h2 className="ux-h2">Optional mentorship</h2>
        <p className="ux-lead">Students can take mentorship if they want extra guidance across these tracks.</p>
        <div className="ux-chips">
          {[['all', 'All tracks'], ['tech', 'Tech & Engineering'], ['growth', 'Data & Marketing']].map(([k, l]) => (
            <button key={k} type="button" className={`ux-chip ${mFilter === k ? 'on' : ''}`} aria-pressed={mFilter === k} onClick={() => setMFilter(k)}>{l}</button>
          ))}
        </div>
        <div className="ux-grid">
          {MENTORSHIP_TRACKS.map(([cat, title, desc]) => (
            <div key={title} className={`ux-k ${mFilter !== 'all' && mFilter !== cat ? 'h' : ''}`}>
              <h3>{title}</h3>
              <p className="ux-lead" style={{ fontSize: 14, marginTop: 6 }}>{desc}</p>
              <Link to="/apply" className="ux-grad" style={{ display: 'inline-block', marginTop: 10, fontWeight: 700, textDecoration: 'none' }}>Apply now →</Link>
            </div>
          ))}
        </div>
      </section>

      <ReviewSection preview />

      <div className="ux-cta">
        <div><h2>Need a stronger resume first?</h2><p>Check your resume against {site.company_name}&apos;s role keywords, see what is missing, and generate a clean PDF.</p></div>
        <Link className="gz-btn" to="/resume">Resume Builder &amp; Checker</Link>
      </div>

      <div className="ux-cta" style={{ marginTop: 16 }}>
        <div><h2>Ready to start?</h2><p>Applying takes about three minutes. Keep your resume ready as a PDF or Word file.</p></div>
        <Link className="gz-btn" to="/apply">Apply now</Link>
      </div>
    </UxPage>
  )
}
