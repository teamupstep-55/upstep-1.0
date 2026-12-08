import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'
import { feeText } from '../../util'

const QUICK = ['Python', 'Excel', 'Tally', 'Java', 'Web Development', 'Data Science', 'Spoken English', 'Digital Marketing']
const PRICES = [['', 'Any price'], ['0-5000', 'Up to ₹5,000'], ['5000-15000', '₹5,000 – ₹15,000'], ['15000-30000', '₹15,000 – ₹30,000'], ['30000-', 'Above ₹30,000']]
const SORTS = [['', 'Best rated'], ['fee_low', 'Price: low to high'], ['fee_high', 'Price: high to low'], ['newest', 'Newest']]
const MODE_LABEL = { offline: 'Classroom', online: 'Online', hybrid: 'Online + Classroom' }

function Enquire({ c, onClose }) {
  const [f, setF] = useState({ name: '', phone: '', message: '' })
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const send = async (e) => {
    e.preventDefault(); setBusy(true); setErr('')
    try {
      const r = await api(`/classes/${c.slug}/enquiry`, { method: 'POST', body: { ...f, message: f.message || `Interested in ${c.title}` } })
      setMsg(r.message)
    } catch (ex) { setErr(ex.message) } finally { setBusy(false) }
  }
  if (msg) return <div className="gz-ok-banner" style={{ margin: 0 }}>{msg}</div>
  return (
    <form onSubmit={send} style={{ display: 'grid', gap: 8 }}>
      {err && <div className="gz-err" role="alert" style={{ margin: 0 }}>{err}</div>}
      <input className="gz-input" placeholder="Your name" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} />
      <input className="gz-input" placeholder="Your phone" inputMode="tel" value={f.phone} onChange={(e) => setF({ ...f, phone: e.target.value })} />
      <div className="ux-row" style={{ gap: 8, display: 'flex' }}>
        <button className="gz-btn blue sm" disabled={busy}>{busy ? 'Sending…' : 'Request callback'}</button>
        <button type="button" className="gz-btn ghost sm" onClick={onClose}>Cancel</button>
      </div>
    </form>
  )
}

export default function Courses() {
  usePageTitle('Courses')
  const { user } = useAuth()
  const [q, setQ] = useState('')
  const [qDeb, setQDeb] = useState('')
  const [location, setLocation] = useState('')
  const [locDeb, setLocDeb] = useState('')
  const [price, setPrice] = useState('')
  const [mode, setMode] = useState('')
  const [sort, setSort] = useState('')
  const [page, setPage] = useState(1)
  const [areas, setAreas] = useState([])
  const [res, setRes] = useState(null)
  const [error, setError] = useState('')
  const [open, setOpen] = useState(null)

  useEffect(() => { api('/courses/facets').then((d) => setAreas(d.areas || [])).catch(() => {}) }, [])
  useEffect(() => { const t = setTimeout(() => { setQDeb(q.trim()); setLocDeb(location.trim()); setPage(1) }, 350); return () => clearTimeout(t) }, [q, location])

  useEffect(() => {
    const p = new URLSearchParams()
    if (qDeb) p.set('q', qDeb)
    if (locDeb) p.set('location', locDeb)
    if (mode) p.set('mode', mode)
    if (sort) p.set('sort', sort)
    if (price) { const [lo, hi] = price.split('-'); if (lo) p.set('fee_min', lo); if (hi) p.set('fee_max', hi) }
    p.set('page', page)
    let alive = true
    setError('')
    api(`/courses?${p}`).then((d) => alive && setRes(d)).catch((e) => alive && setError(e.message))
    return () => { alive = false }
  }, [qDeb, locDeb, price, mode, sort, page])

  const isMember = user?.role === 'member'
  const reset = (fn) => (e) => { fn(e.target.value); setPage(1) }

  return (
    <UxPage>
      <section aria-label="Courses header">
        <span className="pill"><i />Classes near you &amp; online</span>
        <h1 className="ux-h2" style={{ marginTop: 10 }}>Find a course</h1>
        <p className="ux-lead">Compare courses from local classes and institutes by name, location and price. Call or WhatsApp the class directly.</p>

        <div className="ux-jobs-bar">
          <input className="gz-input" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search course, e.g. Python, Excel, Tally…" aria-label="Search courses" />
          <input className="gz-input" type="search" list="course-areas" value={location} onChange={(e) => setLocation(e.target.value)} placeholder="Location, e.g. Kothrud" aria-label="Filter by location" style={{ maxWidth: 240 }} />
          <datalist id="course-areas">{areas.map((a) => <option key={a.name} value={a.name} />)}</datalist>
        </div>
        <div className="ux-jobs-bar">
          <select className="gz-input" value={price} onChange={reset(setPrice)} aria-label="Filter by price" style={{ maxWidth: 220 }}>
            {PRICES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
          <select className="gz-input" value={mode} onChange={reset(setMode)} aria-label="Filter by mode" style={{ maxWidth: 200 }}>
            <option value="">Online &amp; classroom</option><option value="offline">Classroom only</option><option value="online">Online only</option>
          </select>
          <select className="gz-input" value={sort} onChange={reset(setSort)} aria-label="Sort" style={{ maxWidth: 220 }}>
            {SORTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </div>
        <div className="ux-chips">
          {QUICK.map((k) => (
            <button key={k} type="button" className={`ux-chip ${q.toLowerCase() === k.toLowerCase() ? 'on' : ''}`} onClick={() => setQ(q.toLowerCase() === k.toLowerCase() ? '' : k)}>{k}</button>
          ))}
        </div>
      </section>

      <section aria-label="Course listings" style={{ marginTop: 18 }}>
        {error ? <div className="gz-err">{error}</div>
          : !res ? (
            <div className="ux-jobs-grid" aria-hidden="true">
              {Array.from({ length: 6 }).map((_, i) => <div key={i} className="ux-job-card ux-job-skel"><i className="sk-sm" /><i className="sk-lg" /><i className="sk-md" /></div>)}
            </div>
          ) : res.courses.length === 0 ? (
            <div className="gz-card"><h3 style={{ margin: '0 0 6px' }}>No courses match</h3><p className="ux-lead" style={{ fontSize: 14, margin: 0 }}>Try another course name, a nearby area, or a wider price range.</p></div>
          ) : (
            <>
              <p className="ux-rev-role" style={{ margin: '0 0 10px' }}>{res.total} course{res.total === 1 ? '' : 's'} found</p>
              <div className="ux-jobs-grid">
                {res.courses.map((c) => (
                  <article key={c.id} className="ux-job-card">
                    <div className="ux-rev-top">
                      <span className="ux-rev-tag">{c.category}</span>
                      <span className="ux-job-loc">📍 {c.area}</span>
                    </div>
                    <h3>{c.title}</h3>
                    <div className="ux-rev-role">{c.class_name}{c.verified ? ' ✓' : ''}{c.rating ? ` · ★ ${c.rating} (${c.rating_count})` : ''}</div>
                    <div className="ux-course-fee">{feeText(c.fee_min, c.fee_max)}</div>
                    <p className="ux-job-desc">{[c.duration, c.batch_timing, MODE_LABEL[c.mode]].filter(Boolean).join(' · ')}</p>
                    <div style={{ marginTop: 'auto', paddingTop: 8, display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                      {open === c.id ? <div style={{ width: '100%' }}><Enquire c={c} onClose={() => setOpen(null)} /></div> : (
                        <>
                          <a className="gz-btn blue sm" href={`tel:${c.phone}`}>Call</a>
                          {c.whatsapp_link && <a className="gz-btn ghost sm" href={c.whatsapp_link} target="_blank" rel="noopener noreferrer">WhatsApp ↗</a>}
                          <button type="button" className="gz-btn ghost sm" onClick={() => setOpen(c.id)}>Enquire</button>
                        </>
                      )}
                    </div>
                  </article>
                ))}
              </div>
              {res.pages > 1 && (
                <div className="ux-pag">
                  <button className="gz-btn ghost sm" disabled={page <= 1} onClick={() => { setPage(page - 1); window.scrollTo({ top: 0 }) }}>← Prev</button>
                  <span className="ux-rev-role">Page {page} of {res.pages}</span>
                  <button className="gz-btn ghost sm" disabled={page >= res.pages} onClick={() => { setPage(page + 1); window.scrollTo({ top: 0 }) }}>Next →</button>
                </div>
              )}
            </>
          )}
      </section>

      <div className="ux-cta" style={{ marginTop: 32 }}>
        <div><h2>Do you run a class?</h2><p>Register your class for free, add all your courses with fees, and get enquiries from students directly.</p></div>
        {isMember
          ? <Link className="gz-btn" to="/courses/dashboard">Open class dashboard</Link>
          : <Link className="gz-btn" to="/courses/register">Register your class</Link>}
      </div>
    </UxPage>
  )
}