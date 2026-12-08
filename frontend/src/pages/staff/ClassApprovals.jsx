import { useState } from 'react'
import { api } from '../../api'
import { Async, Badge, Empty, Err, PageHead, useAction, useFetch } from '../../components/ui'
import { fmtDateTime } from '../../util'

const TABS = [['pending', 'Waiting'], ['live', 'Approved'], ['hidden', 'Rejected']]

export default function ClassApprovals() {
  const [status, setStatus] = useState('pending')
  const st = useFetch(`/staff/class-requests?status=${status}`, [status])
  const { busy, error, run } = useAction()

  const decide = async (c, action) => {
    if (action === 'reject' && !window.confirm(`Reject ${c.name}? It will not show on the Courses page.`)) return
    const r = await run(() => api(`/staff/class-requests/${c.id}/${action}`, { method: 'POST' }), action === 'approve' ? 'Class approved' : 'Class rejected')
    if (r) st.reload()
  }

  return (
    <>
      <PageHead title="Class approvals" sub="Classes registered from the Courses tab. Approved classes can add courses, which then show to students." />
      <div className="row" style={{ gap: 8, marginBottom: 12 }}>
        {TABS.map(([k, l]) => <button key={k} className={`btn sm ${status === k ? '' : 'ghost'}`} onClick={() => setStatus(k)}>{l}</button>)}
      </div>
      <Err>{error}</Err>
      <Async state={st}>
        {(d) => d.classes.length === 0 ? <div className="box"><Empty title="Nothing here">No classes in this list.</Empty></div> : (
          <div className="scroll-x"><table className="tbl">
            <thead><tr><th>Class</th><th>Contact</th><th>Owner</th><th>Registered</th><th /></tr></thead>
            <tbody>{d.classes.map((c) => (
              <tr key={c.id}>
                <td><b>{c.name}</b><div className="small">{c.category} · {c.area} · {c.mode}</div>{c.description && <div className="small muted">{c.description.slice(0, 140)}</div>}</td>
                <td>{c.phone}{c.email && <div className="small">{c.email}</div>}{c.website && <div className="small">{c.website}</div>}</td>
                <td>{c.owner_name}<div className="small">{c.owner_email}</div></td>
                <td className="small">{fmtDateTime(c.created_at)}{c.status === 'live' && <div><Badge tone="green">{c.courses} courses</Badge></div>}</td>
                <td><div className="row" style={{ gap: 6 }}>
                  {c.status !== 'live' && <button className="btn sm" disabled={busy} onClick={() => decide(c, 'approve')}>Approve</button>}
                  {c.status !== 'hidden' && <button className="btn sm ghost" disabled={busy} onClick={() => decide(c, 'reject')}>Reject</button>}
                </div></td>
              </tr>
            ))}</tbody>
          </table></div>
        )}
      </Async>
    </>
  )
}