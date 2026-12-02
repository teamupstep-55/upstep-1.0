import { Link } from 'react-router-dom'
import { useAuth } from '../../auth'
import { Loading, useFetch } from '../../components/ui'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'
import InstallApp from '../../components/InstallApp'
import Program from './Program'

// The applicant's / intern's own dashboard (after signing in): the whole journey on one screen, one next step at a time.
export default function Me() {
  usePageTitle('My dashboard')
  const { user, logout } = useAuth()
  const st = useFetch('/applicant/me/program')
  const d = st.data
  return (
    <UxPage narrow>
      <div className="ux-hello">
        <span className="gz-av" aria-hidden="true">{user.name[0].toUpperCase()}</span>
        <div><h1 className="ux-h2" style={{ margin: 0 }}>Hey {user.name.split(' ')[0]} 👋</h1>
          {d?.enabled && <p className="gz-muted" style={{ margin: '2px 0 0' }}>{d.track === 'cs' ? '💻' : '📊'} {d.role} · 🗓 {d.timeline_months} month{d.timeline_months > 1 ? 's' : ''}</p>}</div>
        <div className="ux-hello-act"><InstallApp /><button className="gz-btn ghost sm" onClick={logout}>Sign out</button></div>
      </div>
      {st.loading && !d ? <Loading /> : st.error ? (
        <div className="gz-card gz-test"><div style={{ fontSize: '2.6rem' }}>📝</div><h2>No application yet</h2><Link className="gz-btn blue" to="/apply">Apply now</Link></div>
      ) : d && d.enabled ? <Program base="/applicant/me" data={d} reload={st.reload} /> : null}
    </UxPage>
  )
}
