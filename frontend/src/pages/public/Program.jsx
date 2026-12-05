import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api'
import { Loading } from '../../components/ui'

// The 7 steps of the programme. stepIndex = the step the intern is on now (everything before it is done; 7 = all done).
const STEPS = ['Apply', 'Online assessment', 'Qualification result', 'Offer letter', 'Training', 'Real-time project', 'Completion certificate']
const stepIndex = (s) => ({ test_open: 1, cooldown: 1, passed: 3, offer_sent: 3, training: 4, working: 5, submitted: 5, completed: 7 }[s] ?? 0)
const when = (iso) => new Date(iso).toLocaleString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })

function Confetti() {
  const bits = useMemo(() => Array.from({ length: 40 }, (_, i) => ({
    l: `${Math.random() * 100}%`, x: `${(Math.random() - .5) * 160}px`, r: `${Math.random() * 720}deg`, d: `${2.2 + Math.random() * 1.8}s`, w: `${Math.random() * .6}s`,
    c: ['#ffc83d', '#2f9ae0', '#17b26a', '#ef6f6c', '#174a74'][i % 5],
  })), [])
  return <div className="gz-conf" aria-hidden="true">{bits.map((b, i) => <i key={i} style={{ '--l': b.l, '--x': b.x, '--r': b.r, '--d': b.d, '--w': b.w, '--c': b.c }} />)}</div>
}

function Countdown({ to, onDone }) {
  const [left, setLeft] = useState(() => Math.max(0, new Date(to) - Date.now()))
  const fired = useRef(false)
  useEffect(() => {
    const id = setInterval(() => {
      const l = Math.max(0, new Date(to) - Date.now())
      setLeft(l)
      if (l <= 0 && !fired.current) { fired.current = true; onDone && onDone() }
    }, 1000)
    return () => clearInterval(id)
  }, [to, onDone])
  const s = Math.floor(left / 1000), d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60
  const p = (n) => String(n).padStart(2, '0')
  return <span className="gz-count">{d > 0 ? `${d}d ` : ''}{p(h)}:{p(m)}:{p(sec)}</span>
}

// ------------------------------------------------------------------ the test: one question per screen, 20 s ring, clock kept by the server
function McqRunner({ base, onExit }) {
  const [q, setQ] = useState(null)
  const [result, setResult] = useState(null)
  const [selected, setSelected] = useState(null)
  const [left, setLeft] = useState(20)
  const [error, setError] = useState('')
  const selRef = useRef(null), qRef = useRef(null), sending = useRef(false), deadline = useRef(0)
  const take = (d) => { if (d.finished) setResult(d); else setQ(d) }

  useEffect(() => { api(`${base}/mcq/start`, { method: 'POST' }).then(take).catch((e) => setError(e.message)) }, [base])

  const send = useCallback(async () => {
    if (sending.current || !qRef.current) return
    sending.current = true
    try { take(await api(`${base}/mcq/answer`, { method: 'POST', body: { question_id: qRef.current.question.id, answer: selRef.current } })) }
    catch (e) { setError(e.message) } finally { sending.current = false }
  }, [base])

  useEffect(() => {
    qRef.current = q
    if (!q) return undefined
    selRef.current = null; setSelected(null)
    deadline.current = Date.now() + q.seconds_left * 1000
    setLeft(q.seconds_left)
    const id = setInterval(() => {
      const l = Math.max(0, (deadline.current - Date.now()) / 1000)
      setLeft(l)
      if (l <= 0) { clearInterval(id); send() }
    }, 200)
    return () => clearInterval(id)
  }, [q, send])

  useEffect(() => {
    if (!q || result) return undefined
    const h = (e) => { e.preventDefault(); e.returnValue = '' }
    window.addEventListener('beforeunload', h)
    return () => window.removeEventListener('beforeunload', h)
  }, [q, result])

  const pick = (k) => { selRef.current = k; setSelected(k) }

  if (error && !q && !result) return <div className="gz-card"><div className="gz-err">{error}</div><button className="gz-btn ghost" onClick={onExit}>Back</button></div>
  if (result) {
    return (
      <div className="gz-card gz-test">
        {result.passed && <Confetti />}
        <div style={{ fontSize: '3.4rem' }} className="gz-pop">{result.passed ? '🎉' : '💪'}</div>
        <h2>{result.passed ? 'You passed!' : 'So close. Try again!'}</h2>
        <div className="gz-score">{result.score}<span style={{ fontSize: '1.4rem', color: 'var(--mute)' }}> / {result.total}</span></div>
        <p className="gz-muted">Need {result.pass_mark} to pass</p>
        {result.passed && <p>🎁 Your offer letter lands tomorrow.</p>}
        {!result.passed && result.attempts_left > 0 && <p className="gz-hearts">{'❤️'.repeat(result.attempts_left)} <span className="gz-muted" style={{ letterSpacing: 0 }}>{result.attempts_left} {result.attempts_left > 1 ? 'tries' : 'try'} left</span></p>}
        {!result.passed && result.attempts_left === 0 && <p>⏳ Both attempts used. Next try opens after 24 hours.</p>}
        <button className="gz-btn blue" onClick={onExit}>Back to dashboard</button>
      </div>
    )
  }
  if (!q) return <Loading />
  const urgent = left <= 5
  return (
    <div className="gz-card gz-test" key={q.index}>
      <div className="gz-qtop">
        <span>{q.index} / {q.total}</span>
        <div className={`gz-ring ${urgent ? 'urgent' : ''}`} role="timer" aria-label="Time left">
          <svg width="64" height="64" viewBox="0 0 64 64"><circle className="bg" cx="32" cy="32" r="28" /><circle className="fg" cx="32" cy="32" r="28" style={{ strokeDashoffset: 176 * (1 - left / q.seconds_per_question) }} /></svg>
          <b>{Math.ceil(left)}</b>
        </div>
      </div>
      <div className="gz-bar" aria-hidden="true"><i style={{ width: `${((q.index - 1) / q.total) * 100}%` }} /></div>
      <h2 className="gz-q">{q.question.text}</h2>
      {error && <div className="gz-err">{error}</div>}
      <div className="gz-opts">
        {['a', 'b', 'c', 'd'].map((k) => (
          <button key={k} type="button" className={`gz-opt ${selected === k ? 'on' : ''}`} aria-pressed={selected === k} onClick={() => pick(k)}>
            <span className="k">{k.toUpperCase()}</span><span>{q.question.options[k]}</span>
          </button>
        ))}
      </div>
      <button className="gz-btn blue block" style={{ marginTop: 16 }} disabled={!selected} onClick={send}>{q.index === q.total ? 'Finish 🏁' : 'Next →'}</button>
    </div>
  )
}

function JourneyBar({ idx }) {
  const label = idx >= STEPS.length ? 'All steps done 🎉' : STEPS[idx]
  return (
    <div className="ux-journey" aria-label="Your progress">
      <div className="ux-bar" aria-hidden="true">{STEPS.map((s, i) => <i key={s} className={i < idx ? 'on' : i === idx ? 'now' : ''} />)}</div>
      <div className="ux-steplbl"><span>{idx >= STEPS.length ? 'Complete' : <>Step <b>{idx + 1}</b> of {STEPS.length}</>}</span><b>{label}</b></div>
    </div>
  )
}

// ------------------------------------------------------------------ student dashboard after accepting offer
const parseIsoDate = (iso) => {
  const [y, m, d] = String(iso || '').slice(0, 10).split('-').map(Number)
  return (y && m && d) ? new Date(y, m - 1, d) : new Date()
}
const addDaysLocal = (dt, n) => new Date(dt.getFullYear(), dt.getMonth(), dt.getDate() + n)
const fmtShortDate = (dt) => dt.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
const fmtMonthYear = (dt) => dt.toLocaleDateString('en-IN', { month: 'long', year: 'numeric' })

export function InternWorkspace({ base, data, reload, tab, setTab }) {
  const d = data.dashboard || {}
  const totalDays = d.total_days || (data.timeline_months || 1) * 30
  const currentDay = d.current_day || 1
  const cs = data.track === 'cs'
  const startDt = useMemo(() => parseIsoDate(d.start_date), [d.start_date])

  const dayList = useMemo(() => Array.from({ length: totalDays }, (_, i) => {
    const dt = addDaysLocal(startDt, i)
    return { dayNo: i + 1, dt, ym: `${dt.getFullYear()}-${dt.getMonth()}` }
  }), [startDt, totalDays])

  const months = useMemo(() => {
    const map = new Map()
    dayList.forEach((x) => {
      if (!map.has(x.ym)) map.set(x.ym, { ym: x.ym, year: x.dt.getFullYear(), month: x.dt.getMonth(), label: fmtMonthYear(x.dt) })
    })
    return Array.from(map.values())
  }, [dayList])

  const currentYm = dayList[currentDay - 1]?.ym
  const [monthIdx, setMonthIdx] = useState(() => Math.max(0, months.findIndex((m) => m.ym === currentYm)))
  const [selectedDay, setSelectedDay] = useState(currentDay)
  const [repoUrl, setRepoUrl] = useState(d.project_repo_url || '')
  const [note, setNote] = useState('')
  const [finalUrl, setFinalUrl] = useState(data.submission?.github_url || d.project_repo_url || '')
  const [readmeOk, setReadmeOk] = useState(Boolean(d.readme_confirmed || data.submission?.readme_confirmed))
  const [busy, setBusy] = useState('')
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (d.project_repo_url && !repoUrl) setRepoUrl(d.project_repo_url)
    if ((data.submission?.github_url || d.project_repo_url) && !finalUrl) setFinalUrl(data.submission?.github_url || d.project_repo_url || '')
  }, [d.project_repo_url, data.submission?.github_url])

  const logMap = useMemo(() => {
    const m = new Map()
    ;(d.logs || []).forEach((l) => m.set(l.day_no, l))
    return m
  }, [d.logs])

  const completedSet = useMemo(() => new Set(d.completed_days || []), [d.completed_days])
  const pct = Math.round((completedSet.size / Math.max(1, totalDays)) * 100)
  const activeMonth = months[monthIdx] || months[0]

  const calendarCells = useMemo(() => {
    if (!activeMonth) return []
    const firstOfMonth = new Date(activeMonth.year, activeMonth.month, 1)
    const daysInMonth = new Date(activeMonth.year, activeMonth.month + 1, 0).getDate()
    const leadBlanks = firstOfMonth.getDay()
    const byDate = new Map()
    dayList.filter((x) => x.ym === activeMonth.ym).forEach((x) => byDate.set(x.dt.getDate(), x))
    const cells = Array.from({ length: leadBlanks }, (_, i) => ({ blank: true, k: `b-${i}` }))
    for (let dom = 1; dom <= daysInMonth; dom++) {
      cells.push({ blank: false, dom, info: byDate.get(dom) || null, k: `d-${dom}` })
    }
    return cells
  }, [activeMonth, dayList])

  const toggleDay = async (dayNo) => {
    if (dayNo > currentDay || busy) return
    setBusy(`day-${dayNo}`); setError(''); setMsg('')
    try {
      await api(`${base}/internship/day`, { method: 'POST', body: { day_no: dayNo, completed: !completedSet.has(dayNo) } })
      setSelectedDay(dayNo)
      reload()
    } catch (e) { setError(e.message) } finally { setBusy('') }
  }

  const saveRepo = async (e) => {
    e.preventDefault()
    setBusy('repo'); setError(''); setMsg('')
    try {
      await api(`${base}/internship/repo`, { method: 'POST', body: { github_url: repoUrl.trim() } })
      setMsg('Public GitHub repo link saved!')
      if (!finalUrl) setFinalUrl(repoUrl.trim())
      reload()
    } catch (e) { setError(e.message) } finally { setBusy('') }
  }

  const sendUpdate = async (e) => {
    e.preventDefault()
    if (!note.trim()) return
    setBusy('note'); setError(''); setMsg('')
    try {
      await api(`${base}/internship/day`, { method: 'POST', body: { day_no: selectedDay, mentor_note: note.trim(), completed: completedSet.has(selectedDay) || selectedDay <= currentDay } })
      setNote('')
      setMsg(`Day ${selectedDay} update sent to your mentor.`)
      reload()
    } catch (e) { setError(e.message) } finally { setBusy('') }
  }

  const submitFinal = async (e) => {
    e.preventDefault()
    setBusy('final'); setError(''); setMsg('')
    try {
      await api(`${base}/internship/submit`, { method: 'POST', body: { github_url: finalUrl.trim(), readme_confirmed: readmeOk } })
      setMsg('Final project submitted!')
      reload()
    } catch (e) { setError(e.message) } finally { setBusy('') }
  }

  const sub = data.submission
  const canSubmit = Boolean(d.final_unlocked || sub?.review_status === 'changes_requested')
  const selectedDt = addDaysLocal(startDt, selectedDay - 1)
  const sentNotes = (d.logs || []).filter((l) => l.mentor_note).slice().reverse()
  const helpEmail = d.help_email || 'team.upstep@gmail.com'

  if (data.stage === 'completed') {
    return (
      <>
        <div className="page-head"><div><h1>Internship Complete</h1><p>{data.role} · {data.timeline_months} month{data.timeline_months > 1 ? 's' : ''}</p></div></div>
        <Certificate data={data} />
      </>
    )
  }

  const calendarBox = (
    <div className="box">
      <div className="head" style={{ marginBottom: 10 }}>
        <h3 style={{ margin: 0 }}>Progress Calendar</h3>
        {activeMonth && (
          <div className="ux-cal-nav">
            {months.length > 1 && <button type="button" className="ux-cal-btn" disabled={monthIdx === 0} onClick={() => setMonthIdx((i) => i - 1)} aria-label="Previous month">‹</button>}
            <span>{activeMonth.label}</span>
            {months.length > 1 && <button type="button" className="ux-cal-btn" disabled={monthIdx >= months.length - 1} onClick={() => setMonthIdx((i) => i + 1)} aria-label="Next month">›</button>}
          </div>
        )}
      </div>
      <div className="ux-cal-wk">{['S', 'M', 'T', 'W', 'T', 'F', 'S'].map((w, i) => <span key={i}>{w}</span>)}</div>
      <div className="ux-cal-grid">
        {calendarCells.map((c) => {
          if (c.blank) return <div key={c.k} className="ux-cal-cell empty" />
          const info = c.info
          if (!info) return <div key={c.k} className="ux-cal-cell out"><span>{c.dom}</span></div>
          const done = completedSet.has(info.dayNo)
          const locked = info.dayNo > currentDay
          const active = selectedDay === info.dayNo
          return (
            <div
              key={c.k}
              className={`ux-cal-cell in ${done ? 'done' : ''} ${locked ? 'locked' : ''} ${active ? 'sel' : ''}`}
              onClick={() => !locked && setSelectedDay(info.dayNo)}
              title={locked ? `Unlocks Day ${info.dayNo}` : `Day ${info.dayNo} (${fmtShortDate(info.dt)})`}
            >
              <div className="ux-cal-top">
                <b>{c.dom}</b>
                <input
                  type="checkbox"
                  checked={done}
                  disabled={locked || busy === `day-${info.dayNo}`}
                  onClick={(e) => e.stopPropagation()}
                  onChange={() => toggleDay(info.dayNo)}
                  aria-label={`Mark Day ${info.dayNo} completed`}
                />
              </div>
              <small>D{info.dayNo}{logMap.get(info.dayNo)?.mentor_note ? '·💬' : ''}</small>
            </div>
          )
        })}
      </div>
    </div>
  )

  const repoSetupBox = (
    <div className="box">
      <div className="head" style={{ marginBottom: 12 }}>
        <h3 style={{ margin: 0 }}>Day 1 · GitHub Setup & Tasks</h3>
        {d.project_repo_url ? <a className="badge green" href={d.project_repo_url} target="_blank" rel="noopener noreferrer">Repo Saved ↗</a> : <span className="badge blue">Day 1</span>}
      </div>
      <div className="ux-step-pills">
        <a href="https://github.com/new" target="_blank" rel="noopener noreferrer" className="ux-step-pill">1. Create public repo ↗</a>
        <span className="ux-step-pill">2. Share link below</span>
        <span className="ux-step-pill">3. Understand tasks</span>
      </div>
      {data.repo && (
        <details className="alert info" style={{ marginBottom: 12 }}>
          <summary style={{ cursor: 'pointer', fontWeight: 600 }}>Tasks: {data.repo.title}</summary>
          <div style={{ marginTop: 6 }}><a href={data.repo.github_url} target="_blank" rel="noopener noreferrer">{data.repo.github_url}</a></div>
          {data.repo.instructions && <p style={{ margin: '6px 0 0', whiteSpace: 'pre-wrap' }}>{data.repo.instructions}</p>}
        </details>
      )}
      <form onSubmit={saveRepo} style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
        <input className="input" style={{ flex: '1 1 240px' }} type="url" required maxLength={300} value={repoUrl} onChange={(e) => setRepoUrl(e.target.value)} placeholder={cs ? 'https://github.com/username/repo' : 'Paste project link'} aria-label="Day 1 Public GitHub Repo Link" />
        <button className="btn" disabled={busy === 'repo' || !repoUrl.trim()}>{d.project_repo_url ? 'Update' : 'Share link'}</button>
      </form>
    </div>
  )

  const mentorBox = (
    <div className="box">
      <div className="head" style={{ marginBottom: 10 }}>
        <h3 style={{ margin: 0 }}>Message Mentor · Day {selectedDay}</h3>
        <div className="row" style={{ gap: 8 }}>
          <select className="input" style={{ width: 'auto', minHeight: 36, padding: '4px 10px', fontSize: '0.88rem' }} value={selectedDay} onChange={(e) => setSelectedDay(Number(e.target.value))} aria-label="Select day">
            {Array.from({ length: currentDay }, (_, i) => i + 1).reverse().map((dn) => (
              <option key={dn} value={dn}>Day {dn} ({fmtShortDate(addDaysLocal(startDt, dn - 1))})</option>
            ))}
          </select>
        </div>
      </div>
      <form onSubmit={sendUpdate} style={{ display: 'grid', gap: 10 }}>
        <textarea className="input" style={{ minHeight: 74 }} maxLength={1500} value={note} onChange={(e) => setNote(e.target.value)} placeholder={`Day ${selectedDay} update for mentor...`} aria-label="Daily mentor update message" />
        <div><button className="btn sm" disabled={busy === 'note' || !note.trim()}>Send update</button></div>
      </form>
      {sentNotes.length > 0 && (
        <div className="ux-log-list" style={{ marginTop: 12 }}>
          {sentNotes.slice(0, tab === 'mentor' ? 20 : 3).map((l) => (
            <div key={l.day_no} className="ux-log-item"><b>D{l.day_no}:</b> <span>{l.mentor_note}</span></div>
          ))}
        </div>
      )}
    </div>
  )

  const finalBox = (
    <div className="box">
      <div className="head" style={{ marginBottom: 10 }}>
        <h3 style={{ margin: 0 }}>Final Submission · Day {totalDays}</h3>
        {sub ? <span className={`badge ${sub.review_status === 'approved' ? 'green' : sub.review_status === 'changes_requested' ? 'red' : 'blue'}`}>{sub.review_status.replace('_', ' ')}</span>
          : !canSubmit ? <span className="badge gold">Opens {fmtShortDate(parseIsoDate(d.end_date))}</span>
            : <span className="badge green">Open</span>}
      </div>
      {sub && <p className="small" style={{ margin: '0 0 8px' }}><a href={sub.github_url} target="_blank" rel="noopener noreferrer">{sub.github_url}</a></p>}
      {sub?.review_note && <p className="small"><b>Reviewer:</b> {sub.review_note}</p>}
      <form onSubmit={submitFinal} style={{ display: 'grid', gap: 10 }}>
        <input className="input" type="url" required maxLength={300} value={finalUrl} onChange={(e) => setFinalUrl(e.target.value)} disabled={!canSubmit} placeholder={cs ? 'https://github.com/username/final-repo' : 'Final project link'} aria-label="Final submission GitHub link" />
        <label className="ux-readme-chk">
          <input type="checkbox" checked={readmeOk} disabled={!canSubmit} onChange={(e) => setReadmeOk(e.target.checked)} />
          <span>Public repo includes a proper <b>README.md</b></span>
        </label>
        <div><button className="btn gold sm" disabled={!canSubmit || !readmeOk || !finalUrl.trim() || busy === 'final'}>{sub ? 'Update submission' : 'Submit final repo'}</button></div>
      </form>
    </div>
  )

  const helpBox = (
    <div className="box">
      <h3>Help & Support</h3>
      <p>Email <a href={`mailto:${helpEmail}`}><b>{helpEmail}</b></a> for help.</p>
      {setTab && <button type="button" className="btn ghost sm" onClick={() => setTab('overview')}>Back to overview</button>}
    </div>
  )

  return (
    <>
      <div className="page-head">
        <div>
          <h1>{data.role}</h1>
          <p>{data.timeline_months} month{data.timeline_months > 1 ? 's' : ''} · {fmtShortDate(startDt)} – {fmtShortDate(parseIsoDate(d.end_date))}</p>
        </div>
        <span className="badge blue">Day {currentDay} / {totalDays}</span>
      </div>

      <div className="journey">
        <div className="top">
          <h2>Day {currentDay} of {totalDays}</h2>
          <span className="sub">{completedSet.size}/{totalDays} completed ({pct}%)</span>
        </div>
        <div className="ux-daybar" aria-label={`${pct}% completed`}><i style={{ width: `${pct}%` }} /></div>
      </div>

      {error && <div className="alert err" role="alert">{error}</div>}
      {msg && <div className="alert ok" role="status">{msg}</div>}

      {tab === 'overview' && (
        <div className="cols">
          <div className="box">
            <div className="head" style={{ marginBottom: 14 }}>
              <h3 style={{ margin: 0 }}>Today · Day {currentDay}</h3>
              <span className="badge blue">{fmtShortDate(addDaysLocal(startDt, currentDay - 1))}</span>
            </div>
            <ul className="list">
              <li>
                <div><div className="t">Day 1 · GitHub Setup</div><span className="small muted">{d.project_repo_url ? 'Public repo linked' : 'Create public repo & share link'}</span></div>
                {setTab ? <button type="button" className="btn sm" onClick={() => setTab('day1')}>{d.project_repo_url ? 'View' : 'Start'}</button> : null}
              </li>
              <li>
                <div><div className="t">Daily Update · Day {selectedDay}</div><span className="small muted">{logMap.get(selectedDay)?.mentor_note ? 'Sent for this day' : 'Message your mentor'}</span></div>
                {setTab ? <button type="button" className="btn ghost sm" onClick={() => setTab('mentor')}>Message</button> : null}
              </li>
              <li>
                <div><div className="t">Final Submission</div><span className="small muted">{sub ? sub.review_status.replace('_', ' ') : `Opens Day ${totalDays} (${fmtShortDate(parseIsoDate(d.end_date))})`}</span></div>
                {setTab ? <button type="button" className="btn ghost sm" onClick={() => setTab('submit')}>Open</button> : null}
              </li>
            </ul>
          </div>
          <div>{calendarBox}</div>
        </div>
      )}
      {tab === 'day1' && repoSetupBox}
      {tab === 'mentor' && mentorBox}
      {tab === 'submit' && finalBox}
      {tab === 'help' && helpBox}

      <p className="small muted" style={{ marginTop: 18 }}>
        Need help? Contact <a href={`mailto:${helpEmail}`}>{helpEmail}</a>
      </p>
    </>
  )
}

// ------------------------------------------------------------------ completion certificate
function Certificate({ data }) {
  const c = data.certificate
  if (!c || c.revoked_at) return <div className="gz-card ux-cert"><h2>Certificate on hold</h2><p className="gz-muted">Please contact us about your certificate.</p></div>
  return (
    <div className="gz-card gz-hero ux-cert">
      <div className="ux-ok" aria-hidden="true">🏅</div>
      <h2>You did it!</h2>
      <p className="sub" style={{ marginBottom: 4 }}>Your {data.timeline_months}-month {data.role} internship is complete.</p>
      <p style={{ margin: '0 0 14px' }}>Certificate no. <b>{c.cert_no}</b></p>
      <div className="ux-row" style={{ justifyContent: 'center' }}>
        <Link className="gz-btn" to={`/certificate/${c.cert_no}`}>View certificate</Link>
        <Link className="gz-btn ghost" style={{ color: '#fff', borderColor: '#ffffff80', background: 'transparent' }} to={`/verify/${c.cert_no}`}>Verify page</Link>
      </div>
    </div>
  )
}

function ProgramInner({ base, data, reload }) {
  const [running, setRunning] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [party, setParty] = useState(data.stage === 'passed' || data.stage === 'completed')
  const t = data.test
  const idx = data.rejected ? 1 : stepIndex(data.stage)
  const exit = () => { setRunning(false); reload() }
  const accept = async () => {
    setBusy(true); setError('')
    try { await api(`${base}/internship/start`, { method: 'POST' }); setParty(true); reload() } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  if (running) return <McqRunner base={base} onExit={exit} />
  const waiting = !!t.retry_after
  return (
    <>
      {party && <Confetti />}
      <JourneyBar idx={idx} />
      {(data.pipeline === 'shortlisted' || data.pipeline === 'interview_scheduled') && !['offer_sent', 'training', 'working', 'submitted', 'completed'].includes(data.stage) && (
        <div className="gz-card" style={{ background: '#f0fdf4', border: '1px solid #86efac', color: '#14532d' }}>
          <h2 style={{ margin: '0 0 6px' }}>🎉 You have been shortlisted!</h2>
          <p style={{ margin: 0 }}>
            {data.pipeline === 'interview_scheduled'
              ? 'Your interview has been scheduled. Check your email for the date, time, and meeting link.'
              : `Congratulations — our team has shortlisted you for ${data.role}. Check your email for the next steps.`}
          </p>
        </div>
      )}
      {data.rejected && <div className="gz-card">Thanks for applying. We are not moving ahead this time. Try again later 💙</div>}

      {!data.rejected && (data.stage === 'test_open' || data.stage === 'cooldown') && (
        <div className="gz-card gz-hero">
          <h2>{waiting ? 'Take a breather ⏳' : 'Ready for your assessment? 🧠'}</h2>
          <div className="gz-chips"><span className="gz-chip">📝 {t.total} Qs</span><span className="gz-chip">⏱ {t.seconds_per_question}s each</span><span className="gz-chip">🎯 {t.pass_mark} to qualify</span></div>
          <p className="gz-hearts" aria-label={`${t.attempts_left} attempts left`}>{'❤️'.repeat(t.attempts_left)}{'🤍'.repeat(t.max_attempts - t.attempts_left)}</p>
          {waiting ? <><p className="sub">Next try opens in</p><Countdown to={t.retry_after} onDone={reload} /></>
            : t.can_start && <button className="gz-btn" onClick={() => setRunning(true)}>{t.in_progress ? 'Continue test →' : 'Start test →'}</button>}
          {t.history.length > 0 && <div className="gz-chips" style={{ marginBottom: 0 }}>{t.history.map((h) => <span key={h.attempt_no} className="gz-chip">#{h.attempt_no} · {h.score}/{t.total}</span>)}</div>}
        </div>
      )}

      {data.stage === 'passed' && (
        <div className="gz-card gz-hero">
          <div style={{ fontSize: '2.6rem' }} className="gz-float">✅</div>
          <h2>You passed! 🎉</h2>
          {data.offer_due_at ? (
            <>
              <p className="sub">Your offer letter arrives in</p>
              <Countdown to={data.offer_due_at} onDone={reload} />
              <p className="gz-muted" style={{ color: 'rgba(255,255,255,.75)', marginTop: 8 }}>{when(data.offer_due_at)}</p>
            </>
          ) : (
            <p className="sub">Your score has been recorded and sent to the admin for shortlist approval.</p>
          )}
          {t.history.length > 0 && <div className="gz-chips" style={{ marginBottom: 0 }}>{t.history.map((h) => <span key={h.attempt_no} className="gz-chip">#{h.attempt_no} · {h.score}/{t.total}</span>)}</div>}
        </div>
      )}

      {data.stage === 'offer_sent' && data.offer && (
        <div className="gz-card gz-hero">
          <div style={{ fontSize: '2.6rem' }} className="gz-float">💌</div>
          <h2>Your offer letter is here!</h2>
          <div className="gz-chips"><span className="gz-chip">{data.offer.role}</span><span className="gz-chip">🗓 {data.timeline_months} month{data.timeline_months > 1 ? 's' : ''}</span></div>
          {error && <div className="gz-err" role="alert">{error}</div>}
          <div className="ux-row" style={{ marginTop: 0 }}>
            <button className="gz-btn" disabled={busy} onClick={accept}>Accept & start training 📚</button>
          </div>
        </div>
      )}

      {['training', 'working', 'submitted', 'completed'].includes(data.stage) && (
        <InternWorkspace base={base} data={data} reload={reload} tab="overview" />
      )}
    </>
  )
}

export default function Program(props) {
  return <div className="gz gz-inline"><ProgramInner {...props} /></div>
}
