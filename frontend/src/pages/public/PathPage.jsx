import { Link } from 'react-router-dom'
import { usePageTitle } from '../../components/Public'
import { FLOW, UxPage } from '../../components/UxShell'

export default function PathPage() {
  usePageTitle('Your path')
  return (
    <UxPage narrow>
      <h1 className="ux-h2" style={{ marginTop: 16 }}>Your path</h1>
      <p className="ux-lead">From first click to completion certificate, across 1, 3, 4 or 6 months.</p>
      <ol className="ux-flow">{FLOW.map((s, i) => <li key={s.k}><span className="dot" aria-hidden="true">{s.icon}</span><div className="tx"><small>Step {i + 1}</small><h3>{s.t}</h3><p>{s.d}</p></div></li>)}</ol>
      <div className="ux-row"><Link className="gz-btn blue" to="/apply">Apply now</Link></div>
    </UxPage>
  )
}
