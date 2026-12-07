import { useState } from 'react'
import { api } from '../../api'
import { Async, Badge, Empty, Err, Field, PageHead, useAction, useFetch } from '../../components/ui'

export default function JobsAdmin() {
  const st = useFetch('/staff/jobs')
  const { busy, error, run } = useAction()
  const [f, setF] = useState({
    title: '',
    company: '',
    source: 'linkedin',
    category: 'software',
    location: 'Remote',
    apply_url: '',
    description: '',
    featured: true,
  })
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const save = async (e) => {
    e.preventDefault()
    const r = await run(() => api('/staff/jobs', { method: 'POST', body: f }), 'Remote job added')
    if (r) {
      setF({ ...f, title: '', company: '', apply_url: '', description: '' })
      st.reload()
    }
  }

  const sync = async () => {
    const r = await run(() => api('/staff/jobs/sync', { method: 'POST' }), 'Remote feeds synced')
    if (r) st.reload()
  }

  const del = async (id) => {
    const r = await run(() => api(`/staff/jobs/${id}`, { method: 'DELETE' }), 'Removed')
    if (r) st.reload()
  }

  return (
    <>
      <PageHead title="Remote Jobs" sub="Curate LinkedIn remote jobs/posts, Google Careers links, or sync live remote job feeds.">
        <button className="btn gold" disabled={busy} onClick={sync}>{busy ? 'Syncing…' : 'Sync remote feeds'}</button>
      </PageHead>
      <Err>{error}</Err>
      <form className="box" onSubmit={save} style={{ marginBottom: 18 }}>
        <h3 style={{ marginTop: 0 }}>Add featured LinkedIn / Google Careers remote job</h3>
        <div className="grid2">
          <Field label="Job title"><input className="input" value={f.title} onChange={set('title')} required placeholder="e.g. Frontend Developer Intern (Remote)" /></Field>
          <Field label="Company"><input className="input" value={f.company} onChange={set('company')} required placeholder="e.g. Google / TechCorp" /></Field>
          <Field label="Source">
            <select className="input" value={f.source} onChange={set('source')}>
              <option value="linkedin">LinkedIn Job / Post</option>
              <option value="google">Google Careers</option>
              <option value="curated">Other Remote</option>
            </select>
          </Field>
          <Field label="Role track">
            <select className="input" value={f.category} onChange={set('category')}>
              <option value="software">Software &amp; Full Stack</option>
              <option value="frontend">Frontend &amp; React</option>
              <option value="python">Python &amp; Backend</option>
              <option value="data">Data Analyst</option>
              <option value="uiux">UI/UX Design</option>
              <option value="marketing">Digital Marketing</option>
              <option value="hr">HR &amp; Operations</option>
            </select>
          </Field>
        </div>
        <div className="grid2">
          <Field label="Location"><input className="input" value={f.location} onChange={set('location')} placeholder="Remote / Worldwide" /></Field>
          <Field label="Job / Post URL"><input className="input" type="url" value={f.apply_url} onChange={set('apply_url')} required placeholder="https://www.linkedin.com/jobs/..." /></Field>
        </div>
        <Field label="Short summary (optional)"><input className="input" value={f.description} onChange={set('description')} maxLength={400} placeholder="Key skills or note from the post" /></Field>
        <button className="btn" disabled={busy}>Add remote job</button>
      </form>

      <Async state={st}>
        {(d) => !d.jobs.length ? <div className="box"><Empty title="No remote jobs yet">Click Sync remote feeds or add a LinkedIn / Google Careers role above.</Empty></div> : (
          <div className="scroll-x">
            <table className="tbl">
              <thead><tr><th>Title</th><th>Company</th><th>Source</th><th>Category</th><th></th></tr></thead>
              <tbody>
                {d.jobs.map((j) => (
                  <tr key={j.id}>
                    <td><a href={j.apply_url} target="_blank" rel="noopener noreferrer"><b>{j.title}</b></a></td>
                    <td>{j.company}</td>
                    <td><Badge tone={j.featured ? 'gold' : 'blue'}>{j.source}</Badge></td>
                    <td className="small">{j.category}</td>
                    <td><button className="btn ghost sm" disabled={busy} onClick={() => del(j.id)}>Delete</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Async>
    </>
  )
}
