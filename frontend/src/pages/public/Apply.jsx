import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../../api'
import { useAuth, useSite } from '../../auth'
import { Brand } from '../../components/Brand'
import InstallApp from '../../components/InstallApp'
import { Consent, usePageTitle } from '../../components/Public'

const FIELDS = [['cs', '💻', 'Computer Science', 'IT & coding'], ['commerce', '📊', 'Commerce', 'Finance & business']]
const MONTHS = [[1, '⚡'], [3, '🔥'], [4, '🌱'], [6, '🏆']]
const STEP_TITLES = ['What is your thing?', 'How long?', 'About you', 'Last step']

export default function Apply() {
  const site = useSite()
  const nav = useNavigate()
  const { adopt } = useAuth()
  usePageTitle('Apply for the internship')
  const [step, setStep] = useState(0)
  const [track, setTrack] = useState('')
  const [role, setRole] = useState('')
  const [months, setMonths] = useState(0)
  const [v, setV] = useState({ name: '', email: '', phone: '', college: '', password: '', message: '' })
  const [file, setFile] = useState(null)
  const [accepted, setAccepted] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setV({ ...v, [k]: e.target.value })
  const roles = (site.role_tracks || []).filter((r) => r.track === track)
  const picked = roles.find((r) => r.title === role)

  const pickTrack = (k) => {
    setTrack(k); setError('')
    const list = (site.role_tracks || []).filter((r) => r.track === k)
    setRole(list.length === 1 ? list[0].title : '')
  }
  const check = () => {
    if (step === 0 && (!track || !role)) return 'Pick your field and role.'
    if (step === 1 && !months) return 'Pick how long you want to intern.'
    if (step === 2) {
      if (v.name.trim().length < 2) return 'Add your full name.'
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v.email.trim())) return 'Add a valid email.'
      const d = v.phone.replace(/\D/g, '')
      if (d.length < 8 || d.length > 15) return 'Add a valid phone number.'
      if (!v.college.trim()) return 'Add your college.'
    }
    if (step === 3) {
      if (!file) return 'Upload your resume.'
      if (file.size > 3 * 1024 * 1024) return 'Resume must be under 3 MB.'
      if (v.password.length < 8 || !/[A-Za-z]/.test(v.password) || !/\d/.test(v.password)) return 'Password needs 8+ characters with letters and numbers.'
      if (!accepted) return 'Please accept the terms.'
    }
    return ''
  }
  const next = () => { const e = check(); setError(e); if (!e) setStep(step + 1) }
  const submit = async (e) => {
    e.preventDefault()
    if (step < 3) { next(); return }               // Enter key on an earlier step just goes to the next step
    const bad = check(); setError(bad)
    if (bad) return
    const form = new FormData()
    form.set('name', v.name.trim()); form.set('email', v.email.trim()); form.set('phone', v.phone.trim()); form.set('college', v.college.trim())
    form.set('role', role); form.set('timeline_months', String(months)); form.set('password', v.password); form.set('message', v.message)
    form.set('resume', file, file.name); form.set('accept_terms', '1')
    setBusy(true)
    try {
      const d = await api('/applications', { method: 'POST', form })
      if (d.token) { adopt(d.token, d.user); nav('/me', { replace: true }) } else { setStep(4) }
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return (
    <div className="gz">
      <div className="gz-top"><Brand /><div className="gz-who"><InstallApp /><Link to="/login" className="gz-btn ghost sm">Sign in</Link></div></div>
      <div className="gz-wrap">
        {step === 4 ? (
          <div className="gz-card gz-test"><div style={{ fontSize: '3rem' }} className="gz-pop">🎉</div><h2>Application sent!</h2><p className="gz-muted">We will email you the next step.</p><Link className="gz-btn blue" to="/">Home</Link></div>
        ) : (
          <>
            <h1 className="gz-up">Apply in 1 minute ✨</h1>
            <div className="gz-dots" aria-label={`Step ${step + 1} of 4`}>{[0, 1, 2, 3].map((i) => <i key={i} className={i <= step ? 'on' : ''} />)}</div>
            <form className="gz-card" key={step} onSubmit={submit} noValidate style={{ animation: 'gz-in .35s both' }}>
              <h2>{STEP_TITLES[step]}</h2>
              {error && <div className="gz-err" role="alert">{error}</div>}

              {step === 0 && (
                <>
                  <div className="gz-tiles">
                    {FIELDS.map(([k, icon, name, sub]) => <button type="button" key={k} className={`gz-tile ${track === k ? 'on' : ''}`} onClick={() => pickTrack(k)}><span className="big">{icon}</span>{name}<small>{sub}</small></button>)}
                  </div>
                  {track && roles.length > 1 && (
                    <div className="gz-tiles">{roles.map((r) => <button type="button" key={r.title} className={`gz-tile ${role === r.title ? 'on' : ''}`} onClick={() => setRole(r.title)}>{r.title}</button>)}</div>
                  )}
                  {track && roles.length === 1 && <div className="gz-chips"><span className="gz-chip">🎯 {roles[0].title}</span></div>}
                  {picked?.requires_test && <div className="gz-chips"><span className="gz-chip">📝 30 Qs</span><span className="gz-chip">⏱ 30s each</span><span className="gz-chip">🎯 21 to pass</span></div>}
                </>
              )}

              {step === 1 && (
                <div className="gz-tiles">
                  {MONTHS.map(([m, icon]) => <button type="button" key={m} className={`gz-tile ${months === m ? 'on' : ''}`} onClick={() => { setMonths(m); setError('') }}><span className="big">{icon}</span>{m} month{m > 1 ? 's' : ''}</button>)}
                </div>
              )}

              {step === 2 && (
                <>
                  <label className="gz-label" htmlFor="a-name">Full name</label>
                  <input id="a-name" className="gz-input" value={v.name} onChange={set('name')} maxLength={120} autoComplete="name" autoFocus />
                  <label className="gz-label" htmlFor="a-email">Email</label>
                  <input id="a-email" className="gz-input" type="email" value={v.email} onChange={set('email')} maxLength={160} autoComplete="email" />
                  <label className="gz-label" htmlFor="a-phone">Phone</label>
                  <input id="a-phone" className="gz-input" type="tel" value={v.phone} onChange={set('phone')} maxLength={20} autoComplete="tel" />
                  <label className="gz-label" htmlFor="a-college">College</label>
                  <input id="a-college" className="gz-input" value={v.college} onChange={set('college')} maxLength={200} />
                </>
              )}

              {step === 3 && (
                <>
                  <label className="gz-drop"><span style={{ fontSize: '1.8rem' }}>{file ? '📄' : '⬆️'}</span>{file ? file.name : 'Upload resume'}<small className="gz-muted">PDF or DOC, up to 3 MB</small>
                    <input type="file" accept=".pdf,.doc,.docx" onChange={(e) => setFile(e.target.files[0] || null)} /></label>
                  <label className="gz-label" htmlFor="a-pw">Create a password (for your dashboard)</label>
                  <input id="a-pw" className="gz-input" type="password" value={v.password} onChange={set('password')} autoComplete="new-password" placeholder="8+ characters, letters and numbers" />
                  <div style={{ marginTop: 14 }}><Consent checked={accepted} onChange={setAccepted} docs={['terms', 'privacy', 'internship-terms']} /></div>
                  <div style={{ position: 'absolute', left: -9999 }} aria-hidden="true"><input tabIndex={-1} autoComplete="off" /></div>
                </>
              )}

              <div className="gz-row">
                {step > 0 && <button type="button" className="gz-btn ghost" onClick={() => { setError(''); setStep(step - 1) }}>← Back</button>}
                {step < 3 ? <button type="button" className="gz-btn blue" onClick={next}>Next →</button> : <button className="gz-btn" disabled={busy}>{busy ? 'Sending…' : 'Submit 🚀'}</button>}
              </div>
            </form>
            <p className="gz-muted" style={{ textAlign: 'center' }}>Already applied? <Link to="/login">Sign in</Link></p>
          </>
        )}
      </div>
    </div>
  )
}
