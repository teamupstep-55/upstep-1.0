import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api, tokenStore } from '../../api'
import { useAuth } from '../../auth'
import { Consent, PublicShell, usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'
import { Err, Field, useAction } from '../../components/ui'

const TYPO_DOMAINS = {
  'yopmaill.com': 'yopmail.com',
  'gmai.com': 'gmail.com',
  'gmial.com': 'gmail.com',
  'gnail.com': 'gmail.com',
  'gmail.co': 'gmail.com',
  'yaho.com': 'yahoo.com',
  'outlok.com': 'outlook.com',
}

export function Register() {
  usePageTitle('Register as a student')
  const nav = useNavigate()
  const loc = useLocation()
  const { adopt } = useAuth()
  const [step, setStep] = useState(0)
  const [f, setF] = useState({ name: '', email: '', phone: '', category: 'cs', password: '' })
  const [file, setFile] = useState(null)
  const [otp, setOtp] = useState('')
  const [ok, setOk] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const validateDetails = () => {
    if (f.name.trim().length < 2) return 'Enter your full name.'
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(f.email.trim())) return 'Enter a valid email address.'
    const dom = f.email.trim().split('@')[1]?.toLowerCase()
    if (dom && TYPO_DOMAINS[dom]) return `Check your email domain ("@${dom}") — did you mean "@${TYPO_DOMAINS[dom]}"?`
    const d = f.phone.replace(/\D/g, '')
    if (d.length < 8 || d.length > 15) return 'Enter a valid contact number.'
    if (!file) return 'Please attach your resume (PDF or Word).'
    if (file.size > 3 * 1024 * 1024) return 'Resume must be under 3 MB.'
    if (f.password.length < 8 || !/[A-Za-z]/.test(f.password) || !/\d/.test(f.password)) {
      return 'Password needs 8+ characters with letters and numbers.'
    }
    if (!ok) return 'Please accept the Terms of Use, Privacy Policy and Internship Terms.'
    return ''
  }

  const sendOtp = async (e) => {
    e.preventDefault()
    const bad = validateDetails()
    setError(bad)
    if (bad) return
    setBusy(true)
    setNotice('')
    try {
      const r = await api('/auth/send-otp', { method: 'POST', body: { name: f.name.trim(), email: f.email.trim() } })
      setNotice(r.dev_otp ? `${r.message} (Dev OTP: ${r.dev_otp})` : r.message)
      setStep(1)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const verifyAndRegister = async (e) => {
    e.preventDefault()
    if (!/^\d{6}$/.test(otp.trim())) {
      setError('Enter the 6-digit OTP sent to your email.')
      return
    }
    setError('')
    setBusy(true)
    try {
      const form = new FormData()
      form.set('name', f.name.trim())
      form.set('email', f.email.trim())
      form.set('phone', f.phone.trim())
      form.set('category', f.category)
      form.set('password', f.password)
      form.set('otp', otp.trim())
      form.set('resume', file, file.name)
      form.set('accept_terms', '1')
      const r = await api('/auth/register-student', { method: 'POST', form })
      if (r?.token) {
        adopt(r.token, r.user)
        nav(loc.state?.from || '/', { replace: true })
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <UxPage narrow onBack={step === 1 ? () => { setError(''); setStep(0) } : undefined}>
      <h1 className="ux-h2" style={{ marginTop: 16 }}>Student Registration</h1>
      <p className="ux-lead">Register once with email OTP verification and your resume, then apply directly to open roles.</p>
      <div className="ux-bar" aria-label={`Step ${step + 1} of 2`}><i className="on" /><i className={step === 1 ? 'on' : ''} /></div>

      {step === 0 ? (
        <form className="ux-form" onSubmit={sendOtp} noValidate>
          {error && <div className="gz-err" role="alert">{error}</div>}
          <label className="gz-label" htmlFor="r-name">Full name</label>
          <input id="r-name" className="gz-input" value={f.name} onChange={set('name')} required maxLength={120} autoComplete="name" autoFocus />

          <label className="gz-label" htmlFor="r-email">Email ID</label>
          <input id="r-email" className="gz-input" type="email" value={f.email} onChange={set('email')} required maxLength={160} autoComplete="email" />

          <label className="gz-label" htmlFor="r-phone">Contact number</label>
          <input id="r-phone" className="gz-input" type="tel" value={f.phone} onChange={set('phone')} required maxLength={20} autoComplete="tel" />

          <label className="gz-label">Category</label>
          <div className="gz-tiles">
            <button type="button" className={`gz-tile ${f.category === 'cs' ? 'on' : ''}`} onClick={() => setF({ ...f, category: 'cs' })}>
              <span className="big">💻</span>Science / CS<small>IT, software &amp; data</small>
            </button>
            <button type="button" className={`gz-tile ${f.category === 'commerce' ? 'on' : ''}`} onClick={() => setF({ ...f, category: 'commerce' })}>
              <span className="big">📊</span>Commerce<small>Finance, marketing &amp; HR</small>
            </button>
          </div>

          <label className="gz-label" htmlFor="r-file">Resume (PDF or Word, up to 3 MB)</label>
          <label className="gz-drop" htmlFor="r-file">
            <span style={{ fontSize: '1.6rem' }}>{file ? '📄' : '⬆️'}</span>
            {file ? file.name : 'Choose your resume'}
            <input id="r-file" type="file" accept=".pdf,.doc,.docx" onChange={(e) => setFile(e.target.files[0] || null)} />
          </label>

          <label className="gz-label" htmlFor="r-pw">Create password</label>
          <input id="r-pw" className="gz-input" type="password" value={f.password} onChange={set('password')} required autoComplete="new-password" placeholder="8+ characters, letters and numbers" />

          <div style={{ marginTop: 14 }}><Consent checked={ok} onChange={setOk} docs={['terms', 'privacy', 'internship-terms']} /></div>
          <div className="ux-row">
            <button className="gz-btn blue" disabled={busy}>{busy ? 'Sending OTP…' : 'Submit & Send OTP'}</button>
          </div>
          <p className="ux-lead" style={{ textAlign: 'center', marginTop: 14, fontSize: 14 }}>
            Already registered? <Link to="/login" state={loc.state}>Sign in</Link>
          </p>
        </form>
      ) : (
        <form className="ux-form" onSubmit={verifyAndRegister} noValidate>
          {notice && <div className="notice info" style={{ marginBottom: 12 }}>{notice}</div>}
          {error && <div className="gz-err" role="alert">{error}</div>}
          <label className="gz-label" htmlFor="r-otp">Enter 6-digit verification OTP sent to {f.email}</label>
          <input id="r-otp" className="gz-input" inputMode="numeric" maxLength={6} value={otp} onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))} placeholder="123456" autoFocus />
          <div className="ux-row">
            <button type="button" className="gz-btn ghost" onClick={() => { setError(''); setStep(0) }}>← Edit details</button>
            <button type="button" className="gz-btn ghost" disabled={busy} onClick={sendOtp}>Resend OTP</button>
            <button className="gz-btn blue" disabled={busy}>{busy ? 'Verifying…' : 'Verify OTP & Register'}</button>
          </div>
        </form>
      )}
    </UxPage>
  )
}

export function ForgotPassword() {
  usePageTitle('Reset your password')
  const [email, setEmail] = useState('')
  const [msg, setMsg] = useState('')
  const { busy, error, run } = useAction()
  const submit = async (e) => { e.preventDefault(); const r = await run(() => api('/auth/forgot-password', { method: 'POST', body: { email } })); if (r) setMsg(r.message) }
  return (
    <PublicShell>
      <form className="form-card narrow" onSubmit={submit}>
        <h1 style={{ fontSize: '1.9rem' }}>Forgot your password?</h1>
        {msg ? <div className="notice info">{msg} Check your inbox (and spam folder). The link works for one hour.</div> : (
          <>
            <p className="muted" style={{ margin: 0 }}>Enter your email and we will send you a link to choose a new password.</p>
            <Err>{error}</Err>
            <Field label="Email"><input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoFocus /></Field>
            <button className="btn" disabled={busy}>Send reset link</button>
          </>
        )}
        <Link to="/login">Back to sign in</Link>
      </form>
    </PublicShell>
  )
}

export function ResetPassword() {
  usePageTitle('Choose a new password')
  const { token } = useParams()
  const [pw, setPw] = useState('')
  const [done, setDone] = useState(false)
  const { busy, error, run } = useAction()
  const submit = async (e) => { e.preventDefault(); if (await run(() => api('/auth/reset-password', { method: 'POST', body: { token, password: pw } }))) setDone(true) }
  return (
    <PublicShell>
      <form className="form-card narrow" onSubmit={submit}>
        <h1 style={{ fontSize: '1.9rem' }}>Choose a new password</h1>
        {done ? <><div className="notice info">Your password was changed.</div><Link className="btn" to="/login">Sign in</Link></> : (
          <>
            <Err>{error}</Err>
            <Field label="New password" hint="At least 8 characters with letters and numbers"><input className="input" type="password" value={pw} onChange={(e) => setPw(e.target.value)} required autoComplete="new-password" autoFocus /></Field>
            <button className="btn" disabled={busy}>Save password</button>
          </>
        )}
      </form>
    </PublicShell>
  )
}

export function VerifyEmail() {
  usePageTitle('Confirm your email')
  const { token } = useParams()
  const { user, refresh } = useAuth()
  const [state, setState] = useState({ busy: true, error: '' })
  useEffect(() => {
    api('/auth/verify-email', { method: 'POST', body: { token } }).then(() => { setState({ busy: false, error: '' }); if (user) refresh() }).catch((e) => setState({ busy: false, error: e.message }))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])
  return (
    <PublicShell>
      <div className="form-card narrow">
        <h1 style={{ fontSize: '1.9rem' }}>Confirm your email</h1>
        {state.busy ? <p>Checking your link…</p> : state.error ? <Err>{state.error}</Err> : <div className="notice info">Your email is confirmed.</div>}
        <Link className="btn" to="/">Go to home</Link>
      </div>
    </PublicShell>
  )
}
