import { useState } from 'react'
import { Link } from 'react-router-dom'
import { usePageTitle } from '../../components/Public'
import { FLOW, UxPage } from '../../components/UxShell'
import { TrainingRing } from './TrainingUi'

const WEEKS = [
  ['Week 1', 'Tools and basics', 'Set up your tools, learn the basics and meet your team.'],
  ['Week 2', 'Core skills', 'Daily tasks go deeper, with written mentor feedback.'],
  ['Week 3', 'Team practice', 'Work in a small group with the same chat and task flow real teams use.'],
  ['Week 4', 'Interviews and resume', 'Mock interviews, resume sessions and your move to the real project.'],
]

export default function PathPage() {
  usePageTitle('Your path')
  const [open, setOpen] = useState(0)
  return (
    <UxPage narrow>
      <h1 className="ux-h2" style={{ marginTop: 16 }}>Your path</h1>
      <p className="ux-lead">From first click to certificate. Tap a training week to see what you do.</p>
      <ol className="ux-flow">{FLOW.map((s, i) => <li key={s.k}><span className="dot" aria-hidden="true">{s.icon}</span><div className="tx"><small>Step {i + 1}</small><h3>{s.t}</h3><p>{s.d}</p></div></li>)}</ol>
      <h2 className="ux-h2">Inside the training</h2>
      <TrainingRing done={open + 1} total={WEEKS.length} />
      {WEEKS.map(([w, t, d], i) => (
        <button key={w} type="button" className={`ux-wk ${open === i ? 'on' : ''}`} aria-expanded={open === i} onClick={() => setOpen(i)}>
          <div className="hd"><div><b>{w}</b><em>{t}</em></div></div><div className="x"><div>{d}</div></div>
        </button>
      ))}
      <div className="ux-row"><Link className="gz-btn blue" to="/apply">Apply now</Link></div>
    </UxPage>
  )
}
