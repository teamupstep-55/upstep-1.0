import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { fmtDate, fmtDay, fmtTime, KIND_LABEL, OUTCOME, STATUS } from '../../util'
import { Async, Badge, Empty, PageHead, useFetch } from '../../components/ui'
import { RoleWeeklyPlan, WeeklyRepoBox } from '../public/Program'

function Journey({ me, prog }) {
  const total = prog?.total_days || me.training_days
  const day = prog?.current_day || me.day
  if (me.phase === 'project') {
    return (
      <div className="journey">
        <div className="top"><h2>You are on the real project</h2><Badge tone="gold">{OUTCOME[me.outcome][0]}</Badge></div>
        <p className="sub" style={{ margin: '8px 0 0' }}>Training is complete. Your tasks now come from the project team.</p>
      </div>
    )
  }
  const ready = day && day > total
  const wDone = (prog?.weekly_updates || []).length
  const wTotal = prog?.total_weeks || 4
  const pct = prog ? Math.round((wDone / Math.max(1, wTotal)) * 100) : 0
  return (
    <div className="journey">
      <div className="top">
        <h2>{!day ? 'Your training starts soon' : ready ? 'Training period complete' : `Day ${day} of ${total}`}</h2>
        <span className="sub">
          {prog ? `Week ${prog.current_week} of ${wTotal} · ${wDone}/${wTotal} weekly updates` : (me.start_date ? `Started ${fmtDate(me.start_date)}` : 'Start date not set yet')}
        </span>
      </div>
      {prog ? (
        <div className="ux-daybar" aria-label={`${pct}% completed`}><i style={{ width: `${pct}%` }} /></div>
      ) : (
        <div className="ticks" aria-hidden="true">
          {Array.from({ length: total }).map((_, i) => <i key={i} className={day && i + 1 < Math.min(day, total + 1) ? 'done' : day && i + 1 === day ? 'today' : ''} />)}
        </div>
      )}
    </div>
  )
}

export default function Dashboard() {
  const { user } = useAuth()
  const st = useFetch('/student/dashboard')
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [mentorUnread, setMentorUnread] = useState(0)

  useEffect(() => {
    if (!user?.id) return
    let dead = false
    const loadUnread = async () => {
      try {
        const d = await api('/chat/unread?after=0')
        if (dead) return
        const cnt = (d.recent_incoming || []).filter((m) => m.id > Number(localStorage.getItem(`upstep_chat_seen_${user.id}_ch_${m.channel_id}`) || 0)).length
        setMentorUnread(cnt)
      } catch { /* ignore */ }
    }
    loadUnread()
    const id = setInterval(() => { if (!document.hidden) loadUnread() }, 8000)
    return () => { dead = true; clearInterval(id) }
  }, [user?.id])
  return (
    <Async state={st}>
      {(d) => {
        const prog = d.program
        const appInfo = d.application
        return (
          <>
            <PageHead
              title={appInfo ? appInfo.role : `Hello, ${d.me.name.split(' ')[0]}`}
              sub={appInfo ? `${appInfo.timeline_months} month${appInfo.timeline_months > 1 ? 's' : ''} · Here is where you stand today.` : 'Here is where you stand today.'}
            >
              <Link className="btn gold" to="/app/tasks">Open my tasks</Link>
            </PageHead>
            <Journey me={d.me} prog={prog} />
            {d.next_unlock && <p className="small muted" style={{ margin: '-6px 0 14px' }}>Your next task unlocks on {fmtDate(d.next_unlock)}.</p>}
            {d.certificate && (
              <div className="box" style={{ borderColor: '#c9a53a' }}>
                <div className="row between"><div><h3 style={{ margin: 0 }}>🎓 Your certificate is ready</h3><span className="small muted">Grade {d.certificate.grade} · {d.certificate.score}% · no. {d.certificate.cert_no}</span></div>
                  <div className="row"><Link className="btn gold sm" to={`/certificate/${d.certificate.cert_no}`}>View and print</Link><Link className="btn ghost sm" to={`/verify/${d.certificate.cert_no}`}>Public verify page</Link></div></div>
              </div>
            )}
            <div className="stats">
              <div className="stat"><b>{d.stats.due_soon}</b><span>Due in 3 days</span></div>
              <div className={`stat ${d.stats.overdue ? 'warn' : ''}`}><b>{d.stats.overdue}</b><span>Overdue</span></div>
              <div className="stat"><b>{d.stats.in_review}</b><span>Waiting for review</span></div>
              <div className="stat good"><b>{d.stats.completed}<small style={{ fontSize: '1rem' }}>/{d.stats.total}</small></b><span>Tasks completed</span></div>
              <div className="stat"><b>{d.stats.performance == null ? '–' : `${d.stats.performance}%`}</b><span>Performance score</span></div>
            </div>
            {err && <div className="alert err" role="alert">{err}</div>}
            {msg && <div className="alert ok" role="status">{msg}</div>}
            <div className="cols">
              <div>
                <div className="box">
                  <div className="head"><h3>Tasks to do</h3><Link to="/app/tasks">All tasks</Link></div>
                  {d.due_tasks.length === 0 ? <Empty title="You are all caught up">New tasks from your mentor will appear here.</Empty> : (
                    <ul className="list">
                      {d.due_tasks.map((t) => (
                        <li key={t.id}>
                          <div><div className="t">{t.title}</div><span className={`small ${t.display_status === 'overdue' ? 'due-over' : 'muted'}`}>Due {fmtDay(t.due_date)} · {t.max_points} points</span></div>
                          <Badge tone={STATUS[t.display_status][1]}>{STATUS[t.display_status][0]}</Badge>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
                {prog && (
                  <div className="box">
                    <div className="head"><h3>Project & GitHub</h3><Link to="/app/project">Manage</Link></div>
                    <ul className="list">
                      <li>
                        <div><div className="t">Day 1 · Public GitHub Repo</div><span className="small muted">{prog.project_repo_url ? 'Public repo saved' : 'Create public repo & share link'}</span></div>
                        <Link className="btn sm" to="/app/project">{prog.project_repo_url ? 'View' : 'Start'}</Link>
                      </li>
                      <li>
                        <div><div className="t">Final Submission</div><span className="small muted">{prog.submission ? prog.submission.review_status.replace('_', ' ') : `Opens Day ${prog.total_days}`}</span></div>
                        <Link className="btn ghost sm" to="/app/project">Open</Link>
                      </li>
                    </ul>
                  </div>
                )}
                <div className="box">
                  <div className="head"><h3>Coming up this week</h3><Link to="/app/tasks">My tasks</Link></div>
                  {d.upcoming.filter((e) => e.kind !== 'standup').length === 0 ? <Empty title="No sessions this week" /> : (
                    <ul className="list">
                      {d.upcoming.filter((e) => e.kind !== 'standup').map((e, i) => (
                        <li key={i}>
                          <div><div className="t">{e.title}</div><span className="small muted">{fmtDay(e.occurrence_date)}, {fmtTime(e.starts_at)}</span></div>
                          <Badge tone="blue">{e.category || KIND_LABEL[e.kind]}</Badge>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
              <div>
                {prog && (
                  <WeeklyRepoBox dash={prog} base="/applicant/me" reload={st.reload} track={appInfo?.track} onSuccess={setMsg} onError={setErr} />
                )}
                {prog && prog.weekly_plan && (
                  <RoleWeeklyPlan dash={prog} roleFallback={appInfo?.role} />
                )}
                <div className="box">
                  <h3>Your mentor</h3>
                  {d.mentor ? (
                    <>
                      <p style={{ fontSize: '1.25rem', fontFamily: 'var(--font-d)', fontWeight: 700, margin: '0 0 10px', display: 'flex', alignItems: 'center', gap: 8 }}>
                        {mentorUnread > 0 && <span className="ux-wa-badge" aria-label={`${mentorUnread} unread`}>{mentorUnread}</span>}
                        <span>{d.mentor.name}</span>
                      </p>
                      <Link className="btn sm" to="/app/chat">Message your mentor</Link>
                    </>
                  ) : <p className="muted">A mentor has not been assigned yet.</p>}
                </div>
                <div className="box">
                  <h3>Announcements</h3>
                  {d.announcements.length === 0 ? <p className="muted small">Nothing new.</p> : (
                    <ul className="list">{d.announcements.map((a) => <li key={a.id} style={{ display: 'block' }}><div className="t">{a.title}</div>{a.body && <p className="small" style={{ margin: '2px 0' }}>{a.body}</p>}<span className="small muted">{fmtDate(a.created_at)}</span></li>)}</ul>
                  )}
                </div>
              </div>
            </div>
          </>
        )
      }}
    </Async>
  )
}
