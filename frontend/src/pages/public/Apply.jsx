import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../../api'
import { useAuth, useSite } from '../../auth'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'

const FIELDS = [['cs', '💻', 'Science / CS', 'IT & coding'], ['commerce', '📊', 'Commerce', 'Finance & business']]
const MONTHS = [1, 3, 4, 6]
const FALLBACK_ROLES = [{ title: 'Software Engineer Intern', track: 'cs' }, { title: 'Commerce Intern', track: 'commerce' }]

// Register-first internship application: unregistered visitors register via OTP first; registered students land directly on Roles.
export default function Apply() {
  const site = useSite()
  const nav = useNavigate()
  const { user, adopt } = useAuth()
  usePageTitle('Apply for the internship')

  const [track, setTrack] = useState(user?.track === 'commerce' ? 'commerce' : 'cs')
  const [role, setRole] = useState('')
  const [months, setMonths] = useState(0)
  const [file, setFile] = useState(null)
  const [readyDash, setReadyDash] = useState(false)
  const [done, setDone] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (user?.track === 'commerce' || user?.track === 'cs') {
      setTrack(user.track)
    }
  }, [user?.track])

  const allRoles = site.role_tracks && site.role_tracks.length ? site.role_tracks : FALLBACK_ROLES
  const roles = allRoles.filter((r) => r.track === track)

  useEffect(() => {
    if (roles.length === 1) setRole(roles[0].title)
    else if (!roles.some((r) => r.title === role)) setRole('')
  }, [track, allRoles.length])

  const pickTrack = (k) => {
    setTrack(k)
    setError('')
    const list = allRoles.filter((r) => r.track === k)
    setRole(list.length === 1 ? list[0].title : '')
  }

  if (!user) {
    return (
      <UxPage narrow>
        <div className="ux-cert" style={{ textAlign: 'left', maxWidth: 520, margin: '28px auto' }}>
          <span className="pill"><i />Step 1 of 2 · Register first</span>
          <h1 className="ux-h2" style={{ marginTop: 12 }}>Register to apply for an internship</h1>
          <p className="ux-lead">
            New students register first with their name, email OTP verification, contact number, Science/Commerce category, and resume. Right after registering, you can pick your role and apply directly.
          </p>
          <div className="ux-row" style={{ marginTop: 18, gap: 10, flexWrap: 'wrap' }}>
            <Link className="gz-btn blue" to="/register" state={{ from: '/apply' }}>Register now →</Link>
            <Link className="gz-btn ghost" to="/login" state={{ from: '/apply' }}>Already registered? Sign in</Link>
          </div>
        </div>
      </UxPage>
    )
  }

  const submit = async (e) => {
    e.preventDefault()
    if (!track) return setError('Pick your category.')
    if (!role) return setError('Pick a role to apply for.')
    if (!months) return setError('Pick how long you want to intern.')
    if (!user.has_resume && !file) return setError('Please attach your resume.')
    setError('')
    const form = new FormData()
    form.set('role', role)
    form.set('timeline_months', String(months))
    form.set('accept_terms', '1')
    if (file) form.set('resume', file, file.name)
    setBusy(true)
    try {
      const d = await api('/applications', { method: 'POST', form })
      if (d.token) { adopt(d.token, d.user); setReadyDash(true) }
      setDone(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <UxPage narrow>
      {done ? (
        <div className="ux-cert">
          <div className="ux-ok" aria-hidden="true">✓</div>
          {readyDash ? (
            <>
              <h1 className="ux-h2">Application submitted</h1>
              <p className="ux-lead" style={{ margin: '0 auto' }}>Move to your dashboard to take the 30-question online test (21 out of 30 to qualify).</p>
              <div className="ux-row"><button type="button" className="gz-btn blue" onClick={() => nav('/me', { replace: true })}>Move to dashboard →</button></div>
            </>
          ) : (
            <>
              <h1 className="ux-h2">Application submitted</h1>
              <p className="ux-lead" style={{ margin: '0 auto' }}>We have received your application for {role}.</p>
              <div className="ux-row"><Link className="gz-btn ghost" to="/">Home</Link></div>
            </>
          )}
        </div>
      ) : (
        <>
          <h1 className="ux-h2" style={{ marginTop: 16 }}>Choose your internship role</h1>
          <p className="ux-lead">
            Registered as <b>{user.name}</b> ({user.email}) · Resume ready ({user.resume_name || (user.has_resume ? 'on file' : 'attach below')})
          </p>
          <form className="ux-form" onSubmit={submit} noValidate>
            {error && <div className="gz-err" role="alert">{error}</div>}

            <label className="gz-label">Category</label>
            <div className="gz-tiles">
              {FIELDS.map(([k, icon, name, sub]) => (
                <button type="button" key={k} className={`gz-tile ${track === k ? 'on' : ''}`} onClick={() => pickTrack(k)}>
                  <span className="big">{icon}</span>{name}<small>{sub}</small>
                </button>
              ))}
            </div>

            <label className="gz-label">Select role</label>
            {roles.length > 0 && (
              <div className="gz-tiles">
                {roles.map((r) => (
                  <button type="button" key={r.title} className={`gz-tile ${role === r.title ? 'on' : ''}`} onClick={() => { setRole(r.title); setError('') }}>
                    {r.title}
                  </button>
                ))}
              </div>
            )}

            {role && (
              <div className="gz-chips">
                <span className="gz-chip">🎯 {role}</span>
                <span className="gz-chip">📝 30 Qs</span>
                <span className="gz-chip">⏱ 30 s each</span>
                <span className="gz-chip">✅ 21 to qualify</span>
              </div>
            )}

            <label className="gz-label">Duration</label>
            <div className="ux-chips">
              {MONTHS.map((m) => (
                <button type="button" key={m} className={`ux-chip ${months === m ? 'on' : ''}`} aria-pressed={months === m} onClick={() => { setMonths(m); setError('') }}>
                  {m} month{m > 1 ? 's' : ''}
                </button>
              ))}
            </div>

            {!user.has_resume && (
              <>
                <label className="gz-label" htmlFor="a-file">Resume (PDF or Word, up to 3 MB)</label>
                <label className="gz-drop" htmlFor="a-file">
                  <span style={{ fontSize: '1.6rem' }}>{file ? '📄' : '⬆️'}</span>
                  {file ? file.name : 'Choose your resume'}
                  <input id="a-file" type="file" accept=".pdf,.doc,.docx" onChange={(e) => setFile(e.target.files[0] || null)} />
                </label>
              </>
            )}

            <div className="ux-row" style={{ marginTop: 16 }}>
              <button className="gz-btn blue" disabled={busy}>{busy ? 'Submitting…' : 'Apply directly →'}</button>
            </div>
          </form>
        </>
      )}
    </UxPage>
  )
}
