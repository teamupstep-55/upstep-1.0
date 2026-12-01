import { Link } from 'react-router-dom'
import { useAuth } from '../../auth'
import { Brand } from '../../components/Brand'
import { Loading, useFetch } from '../../components/ui'
import { usePageTitle } from '../../components/Public'
import InstallApp from '../../components/InstallApp'
import Program from './Program'

// The intern's own dashboard (after signing in). Everything is on one screen: progress, the next thing to do, the offer, the project.
export default function Me() {
  usePageTitle('My dashboard')
  const { user, logout } = useAuth()
  const st = useFetch('/applicant/me/program')
  const d = st.data
  return (
    <div className="gz">
      <div className="gz-top"><Brand /><div className="gz-who"><InstallApp /><span className="gz-av" aria-hidden="true">{user.name[0].toUpperCase()}</span><button className="gz-btn ghost sm" onClick={logout}>Sign out</button></div></div>
      <div className="gz-wrap">
        <h1 className="gz-up">Hey {user.name.split(' ')[0]} 👋</h1>
        {d?.enabled && <div className="gz-chips"><span className="gz-chip">{d.track === 'cs' ? '💻' : '📊'} {d.role}</span><span className="gz-chip">🗓 {d.timeline_months} month{d.timeline_months > 1 ? 's' : ''}</span></div>}
        {st.loading && !d ? <Loading /> : st.error ? (
          <div className="gz-card gz-test"><div style={{ fontSize: '2.6rem' }}>📝</div><h2>No application yet</h2><Link className="gz-btn blue" to="/apply">Apply now</Link></div>
        ) : d && d.enabled ? <Program base="/applicant/me" data={d} reload={st.reload} /> : null}
      </div>
    </div>
  )
}
