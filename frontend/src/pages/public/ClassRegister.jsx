import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { Loading } from '../../components/ui'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'
import { ClassFields, blankClass } from '../../components/ClassForm'

export default function ClassRegister() {
  usePageTitle('Register your class')
  const { user, ready, adopt } = useAuth()
  const nav = useNavigate()
  const [acct, setAcct] = useState({ name: '', email: '', password: '' })
  const [cls, setCls] = useState(blankClass())
  const [terms, setTerms] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [checking, setChecking] = useState(false)

  // A member who already has a class goes straight to the dashboard.
  useEffect(() => {
    if (user?.role !== 'member') return
    setChecking(true)
    api('/my-class').then((d) => { if (d.class) nav('/courses/dashboard', { replace: true }) }).catch(() => {}).finally(() => setChecking(false))
  }, [user, nav])

  if (!ready || checking) return <UxPage narrow><Loading /></UxPage>
  if (user && user.role !== 'member') {
    return (
      <UxPage narrow>
        <div className="gz-card">
          <h1 className="ux-h2">Use a separate account for your class</h1>
          <p className="ux-lead">You are signed in as {user.role === 'applicant' ? 'an internship applicant' : `a ${user.role}`}. Sign out and register your class with a different email.</p>
          <Link className="gz-btn ghost sm" to="/courses">Back to courses</Link>
        </div>
      </UxPage>
    )
  }

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    if (!terms) { setError('Please accept the Terms of Use and Privacy Policy.'); return }
    setBusy(true)
    try {
      if (!user) {
        const r = await api('/auth/register', { method: 'POST', body: { ...acct, accept_terms: true } })
        adopt(r.token, r.user)
      }
      await api('/my-class', { method: 'POST', body: { ...cls, accept_terms: true } })
      nav('/courses/dashboard', { replace: true, state: { welcome: true } })
    } catch (ex) {
      setError(ex.message)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } finally { setBusy(false) }
  }

  return (
    <UxPage narrow>
      <span className="pill"><i />Free listing for classes &amp; institutes</span>
      <h1 className="ux-h2" style={{ marginTop: 10 }}>Register your class</h1>
      <p className="ux-lead">Create your class account and send your class details. Our team reviews every class. Once approved, you can add your courses with fees from your own dashboard and students will find them on the Courses tab.</p>

      <form className="ux-form" onSubmit={submit} noValidate>
        {error && <div className="gz-err" role="alert">{error}</div>}

        {!user && (
          <div className="gz-card">
            <h3 style={{ margin: 0 }}>1. Your login</h3>
            <label className="gz-label">Your name *</label>
            <input className="gz-input" value={acct.name} onChange={(e) => setAcct({ ...acct, name: e.target.value })} autoComplete="name" />
            <label className="gz-label">Email *</label>
            <input className="gz-input" type="email" value={acct.email} onChange={(e) => setAcct({ ...acct, email: e.target.value })} autoComplete="email" />
            <label className="gz-label">Password *</label>
            <input className="gz-input" type="password" value={acct.password} onChange={(e) => setAcct({ ...acct, password: e.target.value })} autoComplete="new-password" />
            <p className="ux-rev-role" style={{ marginTop: 10 }}>Already registered? <Link to="/login" state={{ from: '/courses/register' }}>Sign in</Link></p>
          </div>
        )}

        <div className="gz-card">
          <h3 style={{ margin: 0 }}>{user ? '1' : '2'}. Class details</h3>
          <ClassFields value={cls} onChange={setCls} />
        </div>

        <label className="ux-cf-terms">
          <input type="checkbox" checked={terms} onChange={(e) => setTerms(e.target.checked)} />
          <span>I accept the <Link to="/terms" target="_blank">Terms of Use</Link> and <Link to="/privacy" target="_blank">Privacy Policy</Link>.</span>
        </label>
        <button className="gz-btn blue block" disabled={busy} style={{ marginTop: 14 }}>{busy ? 'Registering…' : 'Send for approval →'}</button>
      </form>
    </UxPage>
  )
}