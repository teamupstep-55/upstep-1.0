import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../../api'
import { useAuth, useSite } from '../../auth'
import { Consent, usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'

const FIELDS = [['cs', '💻', 'Computer Science', 'IT & coding'], ['commerce', '📊', 'Commerce', 'Finance & business']]
const MONTHS = [1, 3, 4, 6]
const TITLES = ['About you', 'Your internship', 'Last step']
// Used only while the live role list has not loaded (slow wake-up, network blip), so the form never dead-ends.
const FALLBACK_ROLES = [{ title: 'Software Engineer Intern', track: 'cs' }, { title: 'Commerce Intern', track: 'commerce' }]

// Step 1 of the journey: register + apply. Creates the login, then lands on the dashboard where the online assessment waits.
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
  const [readyDash, setReadyDash] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setV({ ...v, [k]: e.target.value })
  const allRoles = site.role_tracks && site.role_tracks.length ? site.role_tracks : FALLBACK_ROLES
  const roles = allRoles.filter((r) => r.track === track)

  const pickTrack = (k) => {
    setTrack(k); setError('')
    const list = allRoles.filter((r) => r.track === k)
    setRole(list.length === 1 ? list[0].title : '')
  }
  const check = () => {
    if (step === 0) {
      if (v.name.trim().length < 2) return 'Add your full name.'
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v.email.trim())) return 'Enter a valid email.'
      const d = v.phone.replace(/\D/g, '')
      if (d.length < 8 || d.length > 15) return 'Add a valid phone number.'
      if (!v.college.trim()) return 'Add your college.'
    }
    if (step === 1) {
      if (!track) return 'Pick your field.'
      if (!role) return roles.length > 1 ? 'Pick a role.' : 'No role is open for this field right now. Please try again in a minute.'
      if (!months) return 'Pick how long you want to intern.'
    }
    if (step === 2) {
      if (!file) return 'Please attach your resume.'
      if (file.size > 3 * 1024 * 1024) return 'Resume must be under 3 MB.'
      if (v.password.length < 8 || !/[A-Za-z]/.test(v.password) || !/\d/.test(v.password)) return 'Password needs 8+ characters with letters and numbers.'
      if (!accepted) return 'Please accept the terms.'
    }
    return ''
  }
  const next = () => { const e = check(); setError(e); if (!e) setStep(step + 1) }
  const submit = async (e) => {
    e.preventDefault()
    if (step < 2) { next(); return }
    const bad = check(); setError(bad)
    if (bad) return
    const form = new FormData()
    form.set('name', v.name.trim()); form.set('email', v.email.trim()); form.set('phone', v.phone.trim()); form.set('college', v.college.trim())
    form.set('role', role); form.set('timeline_months', String(months)); form.set('password', v.password); form.set('message', v.message)
    form.set('resume', file, file.name); form.set('accept_terms', '1')
    setBusy(true)
    try {
      const d = await api('/applications', { method: 'POST', form })
      if (d.token) { adopt(d.token, d.user); setReadyDash(true); setStep(3) } else { setStep(3) }
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return (
    <UxPage narrow>
      {step === 3 ? (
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
              <h1 className="ux-h2">You’re in the queue</h1>
              <p className="ux-lead" style={{ margin: '0 auto' }}>We will email you the next step.</p>
              <div className="ux-row"><Link className="gz-btn ghost" to="/">Home</Link></div>
            </>
          )}
        </div>
      ) : (
        <>
          <h1 className="ux-h2" style={{ marginTop: 16 }}>Apply in 3 steps</h1>
          <p className="ux-lead">About three minutes. Keep your resume ready.</p>
          <div className="ux-bar" aria-label={`Step ${step + 1} of 3`}>{[0, 1, 2].map((i) => <i key={i} className={i <= step ? 'on' : ''} />)}</div>
          <form className="ux-form" key={step} onSubmit={submit} noValidate style={{ animation: 'ux-up .35s both' }}>
            <h2 className="ux-h2" style={{ fontSize: '1.3rem', margin: '4px 0 0' }}>{TITLES[step]}</h2>
            {error && <div className="gz-err" role="alert" style={{ marginTop: 10 }}>{error}</div>}

            {step === 0 && (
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

            {step === 1 && (
              <>
                <label className="gz-label">Your field</label>
                <div className="gz-tiles">
                  {FIELDS.map(([k, icon, name, sub]) => <button type="button" key={k} className={`gz-tile ${track === k ? 'on' : ''}`} onClick={() => pickTrack(k)}><span className="big">{icon}</span>{name}<small>{sub}</small></button>)}
                </div>
                {track && roles.length > 1 && <div className="gz-tiles">{roles.map((r) => <button type="button" key={r.title} className={`gz-tile ${role === r.title ? 'on' : ''}`} onClick={() => setRole(r.title)}>{r.title}</button>)}</div>}
                {track && role && <div className="gz-chips">{roles.length === 1 && <span className="gz-chip">🎯 {roles[0].title}</span>}<span className="gz-chip">📝 30 Qs</span><span className="gz-chip">⏱ 30 s each</span><span className="gz-chip">✅ 21 to qualify</span></div>}
                <label className="gz-label">How long?</label>
                <div className="ux-chips">{MONTHS.map((m) => <button type="button" key={m} className={`ux-chip ${months === m ? 'on' : ''}`} aria-pressed={months === m} onClick={() => { setMonths(m); setError('') }}>{m} month{m > 1 ? 's' : ''}</button>)}</div>
              </>
            )}

            {step === 2 && (
              <>
                <label className="gz-label" htmlFor="a-file">Resume (PDF or Word, up to 3 MB)</label>
                <label className="gz-drop" htmlFor="a-file"><span style={{ fontSize: '1.8rem' }}>{file ? '📄' : '⬆️'}</span>{file ? file.name : 'Choose your resume'}
                  <input id="a-file" type="file" accept=".pdf,.doc,.docx" onChange={(e) => setFile(e.target.files[0] || null)} /></label>
                <label className="gz-label" htmlFor="a-pw">Create a password (for your dashboard)</label>
                <input id="a-pw" className="gz-input" type="password" value={v.password} onChange={set('password')} autoComplete="new-password" placeholder="8+ characters, letters and numbers" />
                <div style={{ marginTop: 14 }}><Consent checked={accepted} onChange={setAccepted} docs={['terms', 'privacy', 'internship-terms']} /></div>
                <div style={{ position: 'absolute', left: -9999 }} aria-hidden="true"><input tabIndex={-1} autoComplete="off" /></div>
              </>
            )}

            <div className="ux-row">
              {step > 0 && <button type="button" className="gz-btn ghost" onClick={() => { setError(''); setStep(step - 1) }}>Back</button>}
              {step < 2 ? <button type="button" className="gz-btn blue" onClick={next}>Continue</button> : <button className="gz-btn blue" disabled={busy}>{busy ? 'Sending…' : 'Submit application'}</button>}
            </div>
          </form>
          <p className="ux-lead" style={{ textAlign: 'center', marginTop: 16, fontSize: 14 }}>Already applied? <Link to="/login">Sign in</Link></p>
        </>
      )}
    </UxPage>
  )
}