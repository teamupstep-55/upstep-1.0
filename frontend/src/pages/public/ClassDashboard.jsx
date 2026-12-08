import { useEffect, useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { Loading } from '../../components/ui'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'
import { ClassFields, CoursesEditor, blankCourse } from '../../components/ClassForm'
import { fmtDateTime } from '../../util'

const STATUS = { live: ['Live on Courses', '#10b981'], pending: ['Waiting for approval', '#d97706'], hidden: ['Hidden by admin', '#dc2626'] }
const toForm = (c) => ({ name: c.name, category: c.category, area: c.area, address: c.address || '', phone: c.phone || '', whatsapp: c.whatsapp || '',
  email: c.email || '', website: c.website || '', mode: c.mode, description: c.description || '' })

export default function ClassDashboard() {
  usePageTitle('Class dashboard')
  const { user, ready, logout } = useAuth()
  const loc = useLocation()
  const [data, setData] = useState(null)
  const [tab, setTab] = useState('courses')
  const [courses, setCourses] = useState([])
  const [cls, setCls] = useState(null)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState(loc.state?.welcome ? 'Your class is registered and sent for admin approval.' : '')
  const [error, setError] = useState('')

  const load = (d) => {
    setData(d)
    if (d.class) { setCls(toForm(d.class)); setCourses(d.courses.length ? d.courses.map((c) => ({ ...c, fee_min: c.fee_min ?? '', fee_max: c.fee_max ?? '' })) : [blankCourse()]) }
  }
  useEffect(() => { if (user?.role === 'member') api('/my-class').then(load).catch((e) => setError(e.message)) }, [user])

  if (!ready) return <UxPage><Loading /></UxPage>
  if (!user) return <Navigate to="/login" replace state={{ from: '/courses/dashboard' }} />
  if (user.role !== 'member') return <Navigate to="/courses/register" replace />
  if (!data) return <UxPage>{error ? <div className="gz-err">{error}</div> : <Loading />}</UxPage>
  if (!data.class) return <Navigate to="/courses/register" replace />

  const save = async (path, body, okText) => {
    setBusy(true); setError(''); setMsg('')
    try { load(await api(path, { method: 'PUT', body })); setMsg(okText) } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const contacted = async (id) => {
    try { await api(`/my-class/enquiries/${id}/contacted`, { method: 'POST' }); load(await api('/my-class')) } catch (e) { setError(e.message) }
  }

  const c = data.class
  const live = c.status === 'live'
  const [stLabel, stColor] = STATUS[c.status] || STATUS.pending
  const newEnq = data.enquiries.filter((e) => e.status === 'new').length
  const TABS = live
    ? [['courses', `Courses (${data.courses.length})`], ['details', 'Class details'], ['enquiries', `Enquiries${newEnq ? ` (${newEnq} new)` : ''}`]]
    : [['details', 'Class details']]
  const curTab = live ? tab : 'details'

  return (
    <UxPage>
      <section>
        <span className="pill"><i style={{ background: stColor }} />{stLabel}</span>
        <h1 className="ux-h2" style={{ marginTop: 10 }}>{c.name}</h1>
        <p className="ux-lead">{c.category} · 📍 {c.area}{c.rating ? ` · ★ ${c.rating} (${c.rating_count} reviews)` : ''}</p>
        <div className="ux-cd-stats">
          <div className="gz-card"><b>{data.courses.length}</b><span>Courses</span></div>
          <div className="gz-card"><b>{newEnq}</b><span>New enquiries</span></div>
          <div className="gz-card"><b>{c.rating ?? '–'}</b><span>Rating</span></div>
        </div>
        <div className="ux-chips">
          {TABS.map(([k, l]) => <button key={k} type="button" className={`ux-chip ${curTab === k ? 'on' : ''}`} onClick={() => { setTab(k); setMsg(''); setError('') }}>{l}</button>)}
        </div>
      </section>

      {c.status === 'pending' && <div className="gz-card"><b>⏳ Waiting for admin approval</b><p className="ux-lead" style={{ fontSize: 14, margin: '6px 0 0' }}>We are checking your class details. Once approved, you can add your courses here and they will show on the Courses tab. We will email you.</p></div>}
      {c.status === 'hidden' && <div className="gz-err">Your class was not approved. Please contact us if you think this is a mistake.</div>}
      {msg && <div className="gz-ok-banner">{msg}</div>}
      {error && <div className="gz-err" role="alert">{error}</div>}

      {curTab === 'courses' && (
        <div className="gz-card">
          <h3 style={{ margin: '0 0 10px' }}>Your courses</h3>
          <CoursesEditor courses={courses} onChange={setCourses} />
          <button className="gz-btn blue" style={{ marginTop: 14 }} disabled={busy} onClick={() => save('/my-class/courses', { courses }, 'Courses saved.')}>{busy ? 'Saving…' : 'Save courses'}</button>
        </div>
      )}

      {curTab === 'details' && cls && (
        <div className="gz-card">
          <ClassFields value={cls} onChange={setCls} categories={data.categories} />
          <button className="gz-btn blue" style={{ marginTop: 14 }} disabled={busy} onClick={() => save('/my-class', cls, 'Class details saved.')}>{busy ? 'Saving…' : 'Save details'}</button>
        </div>
      )}

      {curTab === 'enquiries' && (
        data.enquiries.length === 0
          ? <div className="gz-card"><p className="ux-lead" style={{ margin: 0 }}>No enquiries yet. They appear here when a student taps Enquire on one of your courses.</p></div>
          : <div className="ux-jobs-grid">
            {data.enquiries.map((e) => (
              <article key={e.id} className="ux-job-card">
                <div className="ux-rev-top"><span className="ux-rev-tag">{e.status === 'new' ? 'New' : 'Contacted'}</span><span className="ux-job-loc">{fmtDateTime(e.created_at)}</span></div>
                <h3>{e.name}</h3>
                <div className="ux-rev-role">{e.phone}</div>
                {e.message && <p className="ux-job-desc">{e.message}</p>}
                <div style={{ marginTop: 'auto', display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  <a className="gz-btn blue sm" href={`tel:${e.phone}`}>Call</a>
                  {e.status === 'new' && <button className="gz-btn ghost sm" onClick={() => contacted(e.id)}>Mark contacted</button>}
                </div>
              </article>
            ))}
          </div>
      )}

      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginTop: 24 }}>
        <Link className="gz-btn ghost sm" to="/courses">See Courses tab</Link>
        <button className="gz-btn ghost sm" onClick={logout}>Sign out</button>
      </div>
    </UxPage>
  )
}