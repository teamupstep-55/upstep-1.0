import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api'
import { Loading } from '../../components/ui'
import OfferLetter from './OfferLetter'
import { TrainingRing } from './TrainingUi'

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

function LetterModal({ offer, internship, onClose }) {
  useEffect(() => { const k = (e) => e.key === 'Escape' && onClose(); document.addEventListener('keydown', k); return () => document.removeEventListener('keydown', k) }, [onClose])
  return (
    <div className="gz-ov" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="gz-md" role="dialog" aria-modal="true" aria-label="Offer letter">
        <OfferLetter offer={offer} internship={internship} />
        <div className="bar"><button className="gz-btn blue" onClick={() => window.print()}>⬇ Download PDF</button><button className="gz-btn ghost" onClick={onClose}>Close</button></div>
      </div>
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

// ------------------------------------------------------------------ training: weeks unlock in order; the last one opens the project
function Training({ base, data, reload, onUnlocked }) {
  const t = data.training
  const current = t.weeks.findIndex((w) => w.state === 'open')
  const [open, setOpen] = useState(current < 0 ? 0 : current)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const finish = async (w) => {
    if (!window.confirm(`Mark week ${w.n} (${w.title}) as complete?`)) return
    setBusy(true); setError('')
    try {
      const r = await api(`${base}/training/complete`, { method: 'POST', body: { week: w.n } })
      if (r.unlocked) onUnlocked()
      reload()
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  return (
    <>
      <div className="gz-card">
        <div className="gz-sec"><h2>📚 Your training</h2><span className="gz-chip">{t.done} of {t.total} weeks</span></div>
        <TrainingRing done={t.done} total={t.total} />
        <p className="gz-muted" style={{ textAlign: 'center', margin: 0 }}>{t.done < t.total ? 'Finish every week to unlock your real-time project.' : 'Training complete. Your project is open.'}</p>
      </div>
      {error && <div className="gz-err" role="alert">{error}</div>}
      {t.weeks.map((w, i) => (
        <div key={w.n} className={`ux-wk ${open === i ? 'on' : ''} ${w.state}`} role="group" aria-label={`Week ${w.n}`}>
          <div className="hd" role="button" tabIndex={0} aria-expanded={open === i} onClick={() => setOpen(open === i ? -1 : i)} onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), setOpen(open === i ? -1 : i))}>
            <div><b>Week {w.n}</b><em>{w.title}</em></div>
            <span className="st">{w.state === 'done' ? '✓ Done' : w.state === 'open' ? 'In progress' : '🔒 Locked'}</span>
          </div>
          <div className="x"><div>
            {w.text}
            <ul>{w.items.map((it) => <li key={it}>{it}</li>)}</ul>
            {w.state === 'open' && <button type="button" className="gz-btn blue" disabled={busy} onClick={() => finish(w)}>{w.n === t.total ? 'Finish training & open project 🚀' : `Mark week ${w.n} complete`}</button>}
          </div></div>
        </div>
      ))}
    </>
  )
}

// ------------------------------------------------------------------ real-time project
function Project({ base, data, reload }) {
  const [url, setUrl] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const sub = data.submission
  const cs = data.track === 'cs'
  const daysLeft = data.internship ? Math.max(0, Math.ceil((new Date(data.internship.complete_by) - Date.now()) / 86400000)) : null
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError('')
    try { await api(`${base}/internship/submit`, { method: 'POST', body: { github_url: url.trim() } }); setUrl(''); reload() } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return (
    <>
      <div className="gz-card gz-hero">
        <div className="gz-sec"><h2>🚀 Real-time project</h2>{daysLeft != null && <span className="gz-chip">⏳ {daysLeft} days left</span>}</div>
        {data.repo ? (
          <>
            <p style={{ fontWeight: 700, fontSize: '1.1rem', margin: '4px 0 10px' }}>{data.repo.title}</p>
            <a className="gz-btn" href={data.repo.github_url} target="_blank" rel="noopener noreferrer">{cs ? 'Open repo ↗' : 'Open task ↗'}</a>
            {data.repo.instructions && <details style={{ marginTop: 14, color: '#fff' }}><summary style={{ color: '#fff' }}>Instructions</summary><p style={{ whiteSpace: 'pre-wrap' }}>{data.repo.instructions}</p></details>}
          </>
        ) : <p className="sub">Your {data.timeline_months}-month project is being set up. Check back soon ⏳</p>}
      </div>
      <div className="gz-card">
        <h2>{cs ? '🔗 Submit your GitHub link' : '🔗 Submit your work link'}</h2>
        <p className="gz-muted" style={{ marginTop: 0 }}>{cs ? 'Push your finished project to GitHub, then paste the repo link here.' : 'Finish your task, then paste the link to your work here.'}</p>
        {sub && (
          <div className="gz-chips">
            {sub.review_status === 'submitted' && <span className="gz-chip">⏳ Submitted, waiting for review</span>}
            {sub.review_status === 'changes_requested' && <span className="gz-chip">✏️ Changes asked</span>}
            <a className="gz-chip" href={sub.github_url} target="_blank" rel="noopener noreferrer">View ↗</a>
          </div>
        )}
        {sub?.review_note && <p className="gz-muted"><b>Reviewer:</b> {sub.review_note}</p>}
        {error && <div className="gz-err" role="alert">{error}</div>}
        <form onSubmit={submit} style={{ display: 'grid', gap: 10 }}>
          <input className="gz-input" type="url" required maxLength={300} value={url} onChange={(e) => setUrl(e.target.value)} placeholder={cs ? 'https://github.com/you/project' : 'Paste your Drive / Docs / GitHub link'} aria-label="Link to your work" />
          <button className="gz-btn blue" disabled={busy || !url.trim()}>{sub ? 'Update link' : 'Submit project 🚀'}</button>
        </form>
      </div>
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
  const [letter, setLetter] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [party, setParty] = useState(data.stage === 'passed' || data.stage === 'completed')
  const t = data.test
  const idx = data.rejected ? 1 : stepIndex(data.stage)
  const exit = () => { setRunning(false); reload() }
  const accept = async () => {
    if (!window.confirm(`Accept the offer and start your ${data.timeline_months}-month internship training now?`)) return
    setBusy(true); setError('')
    try { await api(`${base}/internship/start`, { method: 'POST' }); setParty(true); reload() } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  if (running) return <McqRunner base={base} onExit={exit} />
  const waiting = !!t.retry_after
  const hasLetter = !!data.offer && ['offer_sent', 'training', 'working', 'submitted', 'completed'].includes(data.stage)
  return (
    <>
      {party && <Confetti />}
      <JourneyBar idx={idx} />
      {(data.pipeline === 'shortlisted' || data.pipeline === 'interview_scheduled') && data.stage !== 'offer_sent' && (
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
            <button className="gz-btn ghost" style={{ color: '#fff', borderColor: 'rgba(255,255,255,.5)', background: 'transparent' }} onClick={() => setLetter(true)}>View letter</button>
          </div>
        </div>
      )}

      {data.stage === 'training' && data.training && <Training base={base} data={data} reload={reload} onUnlocked={() => setParty(true)} />}
      {(data.stage === 'working' || data.stage === 'submitted') && <Project base={base} data={data} reload={reload} />}
      {data.stage === 'completed' && <Certificate data={data} />}

      {hasLetter && <button className="gz-btn ghost sm" style={{ marginTop: 6 }} onClick={() => setLetter(true)}>📄 View offer letter</button>}
      {letter && data.offer && <LetterModal offer={data.offer} internship={data.internship} onClose={() => setLetter(false)} />}
    </>
  )
}

export default function Program(props) {
  return <div className="gz gz-inline"><ProgramInner {...props} /></div>
}
