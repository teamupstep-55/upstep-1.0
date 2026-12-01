import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { api } from '../../api'
import { Loading } from '../../components/ui'
import OfferLetter from './OfferLetter'

const STEPS = [['📝', 'Applied'], ['🧠', 'Test'], ['🎁', 'Offer'], ['🚀', 'Intern'], ['🏁', 'Submit']]
const stepIndex = (s) => ({ test_open: 1, cooldown: 1, passed: 2, offer_sent: 2, working: 3, submitted: 5 }[s] ?? 0)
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

// ------------------------------------------------------------------ the test: one question per screen, 30 s ring, clock kept by the server
function McqRunner({ base, onExit }) {
  const [q, setQ] = useState(null)
  const [result, setResult] = useState(null)
  const [selected, setSelected] = useState(null)
  const [left, setLeft] = useState(30)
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
        {!result.passed && result.attempts_left === 0 && <p>⏳ Next try opens in 2 days.</p>}
        <button className="gz-btn blue" onClick={onExit}>Back to dashboard</button>
      </div>
    )
  }
  if (!q) return <Loading />
  const urgent = left <= 8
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

function Project({ base, data, reload, onLetter }) {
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
        <div className="gz-sec"><h2>🚀 Your project</h2>{daysLeft != null && <span className="gz-chip">⏳ {daysLeft} days left</span>}</div>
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
        {sub && (
          <div className="gz-chips">
            <span className="gz-chip">✅ Submitted</span>
            {sub.review_status === 'approved' && <span className="gz-chip">🎉 Approved</span>}
            {sub.review_status === 'changes_requested' && <span className="gz-chip">✏️ Changes asked</span>}
            <a className="gz-chip" href={sub.github_url} target="_blank" rel="noopener noreferrer">View ↗</a>
          </div>
        )}
        {sub?.review_note && <p className="gz-muted">{sub.review_note}</p>}
        {error && <div className="gz-err">{error}</div>}
        <form onSubmit={submit} style={{ display: 'grid', gap: 10 }}>
          <input className="gz-input" type="url" required maxLength={300} value={url} onChange={(e) => setUrl(e.target.value)} placeholder={cs ? 'https://github.com/you/project' : 'Paste your Drive / Docs / GitHub link'} aria-label="Link to your work" />
          <button className="gz-btn blue" disabled={busy || !url.trim()}>{sub ? 'Update link' : 'Submit 🚀'}</button>
        </form>
      </div>
      <button className="gz-btn ghost sm" onClick={onLetter}>📄 View offer letter</button>
    </>
  )
}

function ProgramInner({ base, data, reload }) {
  const [running, setRunning] = useState(false)
  const [letter, setLetter] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [party, setParty] = useState(data.stage === 'passed')
  const t = data.test
  const idx = stepIndex(data.stage)
  const exit = () => { setRunning(false); reload() }
  const accept = async () => {
    if (!window.confirm(`Accept the offer and start your ${data.timeline_months}-month internship now?`)) return
    setBusy(true); setError('')
    try { await api(`${base}/internship/start`, { method: 'POST' }); setParty(true); reload() } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  if (running) return <McqRunner base={base} onExit={exit} />
  const waiting = !!t.retry_after
  return (
    <>
      {party && <Confetti />}
      <div className="gz-steps" aria-label="Progress">
        <div className="fill" style={{ width: `${(Math.min(idx, 4) / 4) * 88}%` }} />
        {STEPS.map(([icon, label], i) => <div key={label} className={`gz-step ${i < idx ? 'done' : i === idx ? 'now' : ''}`}><span className="dot">{i < idx ? '✓' : icon}</span>{label}</div>)}
      </div>
      {data.rejected && <div className="gz-card">Thanks for applying. We are not moving ahead this time. Try again later 💙</div>}

      {!data.rejected && (data.stage === 'test_open' || data.stage === 'cooldown') && (
        <div className="gz-card gz-hero">
          <h2>{waiting ? 'Take a breather ⏳' : 'Ready for your test? 🧠'}</h2>
          <div className="gz-chips"><span className="gz-chip">📝 {t.total} Qs</span><span className="gz-chip">⏱ {t.seconds_per_question}s each</span><span className="gz-chip">🎯 {t.pass_mark} to pass</span></div>
          <p className="gz-hearts" aria-label={`${t.attempts_left} attempts left`}>{'❤️'.repeat(t.attempts_left)}{'🤍'.repeat(t.max_attempts - t.attempts_left)}</p>
          {waiting ? <><p className="sub">Next try opens in</p><Countdown to={t.retry_after} onDone={reload} /></>
            : t.can_start && <button className="gz-btn" onClick={() => setRunning(true)}>{t.in_progress ? 'Continue test →' : 'Start test →'}</button>}
          {t.history.length > 0 && <div className="gz-chips" style={{ marginBottom: 0 }}>{t.history.map((h) => <span key={h.attempt_no} className="gz-chip">#{h.attempt_no} · {h.score}/{t.total}</span>)}</div>}
        </div>
      )}

      {data.stage === 'passed' && (
        <div className="gz-card gz-hero">
          <div style={{ fontSize: '2.6rem' }} className="gz-float">🎁</div>
          <h2>You passed! 🎉</h2>
          <p className="sub">Your offer letter drops in</p>
          <Countdown to={data.offer_due_at} onDone={reload} />
          <p className="gz-muted" style={{ color: 'rgba(255,255,255,.75)', marginTop: 8 }}>{when(data.offer_due_at)}</p>
        </div>
      )}

      {data.stage === 'offer_sent' && data.offer && (
        <div className="gz-card gz-hero">
          <div style={{ fontSize: '2.6rem' }} className="gz-float">🎁</div>
          <h2>Your offer is here!</h2>
          <div className="gz-chips"><span className="gz-chip">{data.offer.role}</span><span className="gz-chip">🗓 {data.timeline_months} month{data.timeline_months > 1 ? 's' : ''}</span></div>
          {error && <div className="gz-err">{error}</div>}
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <button className="gz-btn" disabled={busy} onClick={accept}>Accept & start 🚀</button>
            <button className="gz-btn ghost" style={{ color: '#fff', borderColor: 'rgba(255,255,255,.5)' }} onClick={() => setLetter(true)}>View letter</button>
          </div>
        </div>
      )}

      {(data.stage === 'working' || data.stage === 'submitted') && <Project base={base} data={data} reload={reload} onLetter={() => setLetter(true)} />}
      {letter && data.offer && <LetterModal offer={data.offer} internship={data.internship} onClose={() => setLetter(false)} />}
    </>
  )
}

export default function Program(props) {
  return <div className="gz gz-inline"><ProgramInner {...props} /></div>
}
