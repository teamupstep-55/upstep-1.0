import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../auth'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'

export default function Login() {
  const { user, login, ready } = useAuth()
  const nav = useNavigate()
  const loc = useLocation()
  usePageTitle('Sign in')
  const home = (u) => (u.role === 'applicant' ? '/me' : u.role === 'student' ? '/app' : u.role === 'member' ? (loc.state?.from || '/classes') : '/admin')
  const [email, setEmail] = useState('')
  const [pw, setPw] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  if (ready && user && !user.must_change_password) return <Navigate to={home(user)} replace />

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError('')
    try {
      const u = await login(email, pw)
      nav(u.must_change_password ? '/change-password' : home(u), { replace: true })
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return (
    <UxPage narrow>
      <h1 className="ux-h2" style={{ marginTop: 16 }}>Sign in</h1>
      <p className="ux-lead">Applicants, interns, mentors and admins sign in here. Your dashboard has your test, offer letter, training, project and certificate.</p>
      <form className="ux-form" onSubmit={submit} style={{ marginTop: 8 }}>
        {error && <div className="gz-err" role="alert">{error}</div>}
        <label className="gz-label" htmlFor="l-email">Email</label>
        <input id="l-email" className="gz-input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="username" autoFocus />
        <label className="gz-label" htmlFor="l-pw">Password</label>
        <input id="l-pw" className="gz-input" type="password" value={pw} onChange={(e) => setPw(e.target.value)} required autoComplete="current-password" />
        <div className="ux-row"><button className="gz-btn blue" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button></div>
      </form>
      <p className="ux-lead" style={{ marginTop: 16, fontSize: 14 }}><Link to="/forgot-password">Forgot your password?</Link> New here? <Link to="/apply">Apply for the internship</Link> or <Link to="/register">create a free account</Link> to review classes.</p>
    </UxPage>
  )
}
