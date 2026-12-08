import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'

const EMPTY_EDU = { school: '', duration: '', degree: '', location: '' }
const EMPTY_PROJ = { title: '', stack: '', date: '', bullets: '' }
const EMPTY_EXP = { company: '', duration: '', role: '', location: '', bullets: '' }
const EMPTY_LEAD = { org: '', duration: '', title: '', location: '', bullets: '' }

const INITIAL_FORM = {
  category: 'cs',
  role: 'Full Stack Developer',
  name: '',
  location: '',
  email: '',
  phone: '',
  linkedin: '',
  github: '',
  education_items: [{ ...EMPTY_EDU }],
  project_items: [{ ...EMPTY_PROJ }],
  skills: '',
  skills_frameworks: '',
  skills_tools: '',
  coursework: '',
  experience_items: [],
  leadership_items: [],
}

function ScoreRing({ score, potential }) {
  const s = Math.max(0, Math.min(100, Number(score || 0)))
  const r = 44
  const c = 2 * Math.PI * r
  const offset = c * (1 - s / 100)
  const stroke = s >= 75 ? '#16a34a' : s >= 45 ? '#d97706' : '#dc2626'
  return (
    <div className="ux-ats-hero">
      <div className="ux-ats-ring">
        <svg width="112" height="112" viewBox="0 0 112 112" aria-hidden="true">
          <circle cx="56" cy="56" r={r} fill="none" stroke="var(--line)" strokeWidth="9" />
          <circle
            cx="56" cy="56" r={r} fill="none" stroke={stroke} strokeWidth="9"
            strokeLinecap="round" strokeDasharray={c} strokeDashoffset={offset}
            transform="rotate(-90 56 56)"
          />
        </svg>
        <div className="ux-ats-ring-val">
          <b>{s}</b>
          <small>/ 100</small>
        </div>
      </div>
      <div>
        <div style={{ fontWeight: 700, fontSize: 16 }}>Your ATS score is {s} out of 100</div>
        {potential != null && potential > s && (
          <div className="ux-ats-pot">Potential after fixes: <b>{potential}</b></div>
        )}
      </div>
    </div>
  )
}

function LivePaper({ form, isSci }) {
  const edu = form.education_items.filter((e) => e.school || e.degree)
  const proj = form.project_items.filter((p) => p.title || p.bullets)
  const exp = form.experience_items.filter((e) => e.company || e.role)
  const lead = form.leadership_items.filter((l) => l.org || l.title)
  const coursework = form.coursework.split(/[,;\n]+/).map((s) => s.trim()).filter(Boolean)
  const contact = [form.phone, form.email, form.linkedin, form.github].filter(Boolean).join('  |  ')

  return (
    <div className="ux-paper" aria-label="Live resume preview">
      <div className="p-head">
        <h3>{(form.name || 'YOUR NAME').toUpperCase()}</h3>
        {form.location && <div className="p-city">{form.location}</div>}
        {contact && <div className="p-meta">{contact}</div>}
      </div>

      {edu.length > 0 && (
        <div className="p-sec">
          <h4>EDUCATION</h4>
          {edu.map((e, i) => (
            <div key={i} className="p-item">
              <div className="p-row"><b>{e.school}</b><b>{e.duration}</b></div>
              <div className="p-row"><i>{e.degree}</i><i>{e.location}</i></div>
            </div>
          ))}
        </div>
      )}

      {coursework.length > 0 && (
        <div className="p-sec">
          <h4>RELEVANT COURSEWORK</h4>
          <div className="p-cw">
            {coursework.map((c, i) => <span key={i}>• {c}</span>)}
          </div>
        </div>
      )}

      {exp.length > 0 && (
        <div className="p-sec">
          <h4>EXPERIENCE</h4>
          {exp.map((e, i) => (
            <div key={i} className="p-item">
              <div className="p-row"><b>{e.company}</b><b>{e.duration}</b></div>
              <div className="p-row"><i>{e.role}</i><i>{e.location}</i></div>
              <ul>{e.bullets.split('\n').map((b) => b.replace(/^[-*•]\s*/, '').trim()).filter(Boolean).map((b, k) => <li key={k}>{b}</li>)}</ul>
            </div>
          ))}
        </div>
      )}

      {proj.length > 0 && (
        <div className="p-sec">
          <h4>PROJECTS</h4>
          {proj.map((p, i) => (
            <div key={i} className="p-item">
              <div className="p-row">
                <span><b>{p.title}</b>{p.stack ? <> | <i>{p.stack}</i></> : null}</span>
                <b>{p.date}</b>
              </div>
              <ul>{p.bullets.split('\n').map((b) => b.replace(/^[-*•]\s*/, '').trim()).filter(Boolean).map((b, k) => <li key={k}>{b}</li>)}</ul>
            </div>
          ))}
        </div>
      )}

      {(form.skills || form.skills_frameworks || form.skills_tools) && (
        <div className="p-sec">
          <h4>{isSci ? 'TECHNICAL SKILLS' : 'SKILLS & TOOLS'}</h4>
          {form.skills && <p className="p-sk"><b>{isSci ? 'Languages & Core:' : 'Core Commerce Skills:'}</b> {form.skills}</p>}
          {form.skills_frameworks && <p className="p-sk"><b>{isSci ? 'Technologies / Frameworks:' : 'Domain Expertise:'}</b> {form.skills_frameworks}</p>}
          {form.skills_tools && <p className="p-sk"><b>{isSci ? 'Developer Tools:' : 'Software & Tools:'}</b> {form.skills_tools}</p>}
        </div>
      )}

      {lead.length > 0 && (
        <div className="p-sec">
          <h4>LEADERSHIP / EXTRACURRICULAR</h4>
          {lead.map((l, i) => (
            <div key={i} className="p-item">
              <div className="p-row"><b>{l.org}</b><b>{l.duration}</b></div>
              <div className="p-row"><i>{l.title}</i><i>{l.location}</i></div>
              <ul>{l.bullets.split('\n').map((b) => b.replace(/^[-*•]\s*/, '').trim()).filter(Boolean).map((b, k) => <li key={k}>{b}</li>)}</ul>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function AtsReport({ result, addSkill, canAddSkill }) {
  return (
    <div style={{ display: 'grid', gap: 14 }}>
      <ScoreRing score={result.score} potential={result.potential_score} />

      {result.breakdown && result.breakdown.length > 0 && (
        <div className="ux-ats-bars">
          {result.breakdown.map((b) => (
            <div key={b.label} className="ux-ats-bar">
              <div className="ux-ats-bar-top">
                <span>{b.label}</span>
                <b>{b.score}/100</b>
              </div>
              <div className="ux-ats-track"><i style={{ width: `${b.score}%` }} /></div>
            </div>
          ))}
        </div>
      )}

      {(result.issues?.length > 0 || result.fixes?.length > 0) && (
        <div className="ux-ats-grid2">
          <div className="ux-ats-box bad">
            <h4>Issues found</h4>
            <ol>
              {(result.issues || []).map((t, i) => <li key={i}>{t}</li>)}
            </ol>
          </div>
          <div className="ux-ats-box good">
            <h4>Recommended fixes</h4>
            <ul>
              {(result.fixes || []).map((t, i) => <li key={i}>✓ {t}</li>)}
            </ul>
          </div>
        </div>
      )}

      <div className="ux-res-sec" style={{ marginTop: 0 }}>
        <h4>Matched keywords ({result.matched_keywords.length})</h4>
        <div className="ux-res-kws">
          {result.matched_keywords.length === 0
            ? <span className="muted">None matched yet.</span>
            : result.matched_keywords.map((kw) => <span key={kw} className="ux-kw-tag ok">✓ {kw}</span>)}
        </div>
      </div>

      <div className="ux-res-sec" style={{ marginTop: 0 }}>
        <h4>Missing keywords ({result.missing_keywords.length})</h4>
        <div className="ux-res-kws">
          {result.missing_keywords.length === 0
            ? <span className="ux-kw-tag ok">All target keywords covered!</span>
            : result.missing_keywords.map((kw) => (
              canAddSkill
                ? <button key={kw} type="button" className="ux-kw-tag miss" onClick={() => addSkill(kw)}>+ {kw}</button>
                : <span key={kw} className="ux-kw-tag miss">{kw}</span>
            ))}
        </div>
      </div>
    </div>
  )
}

export default function Resume() {
  usePageTitle('ATS Resume Builder & Checker')
  const { user } = useAuth()
  const [tab, setTab] = useState('check')
  const [rightView, setRightView] = useState('preview')
  const [roles, setRoles] = useState([])
  const [form, setForm] = useState(INITIAL_FORM)
  const [pasteText, setPasteText] = useState('')
  const [file, setFile] = useState(null)
  const [busy, setBusy] = useState(false)
  const [pdfBusy, setPdfBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  useEffect(() => {
    if (user) {
      setForm((prev) => ({
        ...prev,
        name: prev.name || user.name || '',
        email: prev.email || user.email || '',
        phone: prev.phone || user.phone || '',
        category: user.track === 'commerce' ? 'commerce' : prev.category,
      }))
    }
  }, [user])

  useEffect(() => {
    let alive = true
    api('/resume/roles')
      .then((d) => alive && setRoles(d.roles || []))
      .catch(() => {})
    return () => { alive = false }
  }, [])

  const visibleRoles = useMemo(() => {
    if (!roles.length) return []
    const match = roles.filter((r) => (r.track || 'cs') === form.category)
    return match.length ? match : roles
  }, [roles, form.category])

  useEffect(() => {
    if (visibleRoles.length && !visibleRoles.some((r) => r.title === form.role)) {
      setForm((prev) => ({ ...prev, role: visibleRoles[0].title }))
    }
  }, [visibleRoles, form.role])

  const selectedKeywords = useMemo(() => {
    const hit = roles.find((r) => r.title === form.role)
    return hit ? hit.keywords : []
  }, [roles, form.role])

  const setField = (k) => (e) => setForm((prev) => ({ ...prev, [k]: e.target.value }))
  const updateList = (listKey, idx, key, val) => setForm((prev) => ({
    ...prev,
    [listKey]: prev[listKey].map((item, i) => (i === idx ? { ...item, [key]: val } : item)),
  }))
  const addList = (listKey, template) => setForm((prev) => ({ ...prev, [listKey]: [...prev[listKey], { ...template }] }))
  const removeList = (listKey, idx) => setForm((prev) => ({ ...prev, [listKey]: prev[listKey].filter((_, i) => i !== idx) }))

  const addSkill = (kw) => {
    setForm((prev) => {
      const existing = prev.skills.split(',').map((s) => s.trim()).filter(Boolean)
      if (existing.some((s) => s.toLowerCase() === kw.toLowerCase())) return prev
      return { ...prev, skills: [...existing, kw].join(', ') }
    })
  }

  const validateCompulsory = () => {
    if (!form.name.trim()) return 'Enter your Full Name (required).'
    if (!form.location.trim()) return 'Enter your City / State (required).'
    if (!form.email.trim()) return 'Enter your Email (required).'
    if (!form.phone.trim()) return 'Enter your Phone number (required).'
    if (!form.education_items.some((e) => e.school.trim() && e.degree.trim())) {
      return 'Add at least 1 Education entry (University/College and Degree).'
    }
    if (!form.project_items.some((p) => p.title.trim() && p.bullets.trim())) {
      return 'Add at least 1 Project with its title and bullet description.'
    }
    if (!form.skills.trim() && !form.skills_frameworks.trim() && !form.skills_tools.trim()) {
      return form.category === 'cs' ? 'Add your Technical Skills (required).' : 'Add your Skills (required).'
    }
    return ''
  }

  const runCheck = async (e) => {
    if (e) e.preventDefault()
    setError('')
    setBusy(true)
    try {
      let res
      if (tab === 'check') {
        const fd = new FormData()
        fd.append('role', form.role)
        if (file) fd.append('file', file)
        else fd.append('resume_text', pasteText)
        res = await api('/resume/check', { method: 'POST', form: fd })
      } else {
        res = await api('/resume/check', { method: 'POST', body: form })
        setRightView('ats')
      }
      setResult(res)
    } catch (err) {
      setError(err.message || 'Could not check resume.')
    } finally {
      setBusy(false)
    }
  }

  const downloadPdf = async () => {
    setError('')
    const bad = validateCompulsory()
    if (bad) return setError(bad)
    setPdfBusy(true)
    try {
      const res = await api('/resume/generate', { method: 'POST', body: form, raw: true })
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `Resume-${form.name.trim().replace(/[^A-Za-z0-9_-]+/g, '-') || 'Candidate'}.pdf`
      document.body.appendChild(a)
      a.click()
      a.remove()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(err.message || 'Could not generate PDF.')
    } finally {
      setPdfBusy(false)
    }
  }

  const isSci = form.category === 'cs'

  return (
    <UxPage>
      <section aria-label="ATS Resume Builder and Checker">
        <span className="pill"><i />ATS Keyword Checker &amp; Resume Studio</span>
        <h1 className="ux-h1">Check &amp; build your <span>resume</span></h1>
        <p className="ux-lead">
          Check your ATS resume score directly without signing in—or register/sign in to build and download a clean ATS-friendly PDF tailored for Science or Commerce roles.
        </p>

        {/* Underlined side-by-side tabs (active tab has dark bottom underline) */}
        <div className="ux-tabs-line" role="tablist" aria-label="Resume tools">
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'check'}
            className={`ux-tab-link ${tab === 'check' ? 'on' : ''}`}
            onClick={() => { setTab('check'); setError('') }}
          >
            Check ATS Score
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'build'}
            className={`ux-tab-link ${tab === 'build' ? 'on' : ''}`}
            onClick={() => { setTab('build'); setError('') }}
          >
            Create &amp; Download Resume
          </button>
        </div>

        {tab === 'build' && !user ? (
          <div className="ux-card" style={{ padding: 28, marginTop: 18, maxWidth: 640 }}>
            <h2 className="ux-h2" style={{ marginTop: 0 }}>Register or sign in to build your resume</h2>
            <p className="ux-lead" style={{ marginBottom: 18 }}>
              Checking your ATS score works right away without an account. To create and download your formatted ATS resume PDF, please register or sign in first.
            </p>
            <div className="ux-row" style={{ gap: 10, flexWrap: 'wrap' }}>
              <Link className="gz-btn blue" to="/register" state={{ from: '/resume' }}>Register now →</Link>
              <Link className="gz-btn ghost" to="/login" state={{ from: '/resume' }}>Already registered? Sign in</Link>
              <button type="button" className="gz-btn ghost" onClick={() => setTab('check')}>← Check existing resume instead</button>
            </div>
          </div>
        ) : (
          <div className="ux-res-layout">
            <form className="ux-card ux-res-form" onSubmit={runCheck} noValidate>
              <div className="ux-res-grid2" style={{ marginBottom: 14 }}>
                <div className="ux-res-field" style={{ marginBottom: 0 }}>
                  <label>Category *</label>
                  <div className="ux-chips" style={{ margin: 0 }}>
                    <button type="button" className={`ux-chip ${isSci ? 'on' : ''}`} onClick={() => setForm((p) => ({ ...p, category: 'cs' }))}>
                      Science / Tech
                    </button>
                    <button type="button" className={`ux-chip ${!isSci ? 'on' : ''}`} onClick={() => setForm((p) => ({ ...p, category: 'commerce' }))}>
                      Commerce
                    </button>
                  </div>
                </div>
                <div className="ux-res-field" style={{ marginBottom: 0 }}>
                  <label htmlFor="res-role">Target role on UpStep *</label>
                  <select id="res-role" className="ux-input" value={form.role} onChange={setField('role')}>
                    {(visibleRoles.length ? visibleRoles : [{ title: form.role }]).map((r) => (
                      <option key={r.title} value={r.title}>{r.title}</option>
                    ))}
                  </select>
                </div>
              </div>

              {tab === 'check' ? (
                <>
                  <div className="ux-res-field">
                    <label htmlFor="res-file">Upload Resume (PDF or TXT, up to 3 MB)</label>
                    <input id="res-file" type="file" accept=".pdf,.txt,.md" className="ux-input" onChange={(e) => setFile(e.target.files?.[0] || null)} />
                  </div>
                  <div className="ux-res-field">
                    <label htmlFor="res-paste">Or paste your resume text</label>
                    <textarea id="res-paste" className="ux-input" rows={10} placeholder="Paste your skills, projects, education, and experience here..." value={pasteText} onChange={(e) => setPasteText(e.target.value)} />
                  </div>
                </>
              ) : (
                <>
                  <h3 className="ux-res-subhead">Compulsory Details</h3>
                  <div className="ux-res-grid2">
                    <div className="ux-res-field">
                      <label htmlFor="res-name">Full name *</label>
                      <input id="res-name" className="ux-input" value={form.name} onChange={setField('name')} placeholder="Aarav Sharma" />
                    </div>
                    <div className="ux-res-field">
                      <label htmlFor="res-loc">City / State *</label>
                      <input id="res-loc" className="ux-input" value={form.location} onChange={setField('location')} placeholder="Pune, Maharashtra" />
                    </div>
                    <div className="ux-res-field">
                      <label htmlFor="res-email">Email *</label>
                      <input id="res-email" type="email" className="ux-input" value={form.email} onChange={setField('email')} placeholder="aarav@gmail.com" />
                    </div>
                    <div className="ux-res-field">
                      <label htmlFor="res-phone">Phone *</label>
                      <input id="res-phone" className="ux-input" value={form.phone} onChange={setField('phone')} placeholder="+91 98765 43210" />
                    </div>
                  </div>

                  <div className="ux-res-group">
                    <div className="ux-res-ghead">
                      <b>Education *</b>
                      <button type="button" className="ux-kw-btn" onClick={() => addList('education_items', EMPTY_EDU)}>+ Add education</button>
                    </div>
                    {form.education_items.map((ed, i) => (
                      <div key={i} className="ux-res-box">
                        <div className="ux-res-grid2">
                          <input className="ux-input" placeholder="University / College *" value={ed.school} onChange={(e) => updateList('education_items', i, 'school', e.target.value)} />
                          <input className="ux-input" placeholder="Dates (e.g. Aug 2022 – May 2026)" value={ed.duration} onChange={(e) => updateList('education_items', i, 'duration', e.target.value)} />
                          <input className="ux-input" placeholder={isSci ? 'Degree (e.g. B.Tech in Computer Science) *' : 'Degree (e.g. B.Com / BBA Finance) *'} value={ed.degree} onChange={(e) => updateList('education_items', i, 'degree', e.target.value)} />
                          <input className="ux-input" placeholder="City, State" value={ed.location} onChange={(e) => updateList('education_items', i, 'location', e.target.value)} />
                        </div>
                        {form.education_items.length > 1 && (
                          <button type="button" className="ux-res-del" onClick={() => removeList('education_items', i)}>Remove</button>
                        )}
                      </div>
                    ))}
                  </div>

                  <div className="ux-res-group">
                    <div className="ux-res-ghead">
                      <b>Projects *</b>
                      <button type="button" className="ux-kw-btn" onClick={() => addList('project_items', EMPTY_PROJ)}>+ Add project</button>
                    </div>
                    {form.project_items.map((pr, i) => (
                      <div key={i} className="ux-res-box">
                        <div className="ux-res-grid2" style={{ marginBottom: 8 }}>
                          <input className="ux-input" placeholder="Project title *" value={pr.title} onChange={(e) => updateList('project_items', i, 'title', e.target.value)} />
                          <input className="ux-input" placeholder={isSci ? 'Tech stack (Python, React, PostgreSQL)' : 'Tools used (Excel, Tally, GA4)'} value={pr.stack} onChange={(e) => updateList('project_items', i, 'stack', e.target.value)} />
                        </div>
                        <input className="ux-input" style={{ marginBottom: 8 }} placeholder="Month / Year (e.g. Nov 2026)" value={pr.date} onChange={(e) => updateList('project_items', i, 'date', e.target.value)} />
                        <textarea className="ux-input" rows={3} placeholder="One bullet per line (Built, Deployed, Reduced load time by 40%...)" value={pr.bullets} onChange={(e) => updateList('project_items', i, 'bullets', e.target.value)} />
                        {form.project_items.length > 1 && (
                          <button type="button" className="ux-res-del" onClick={() => removeList('project_items', i)}>Remove</button>
                        )}
                      </div>
                    ))}
                  </div>

                  <div className="ux-res-field">
                    <label htmlFor="res-skills">{isSci ? 'Technical Skills — Languages & Core *' : 'Skills — Core Commerce Skills *'}</label>
                    <input id="res-skills" className="ux-input" value={form.skills} onChange={setField('skills')} placeholder={isSci ? 'Python, JavaScript, SQL, HTML/CSS' : 'Financial Analysis, Accounting, SEO, Communication'} />
                    {selectedKeywords.length > 0 && (
                      <div className="ux-res-kwrow">
                        <small>Site keywords for {form.role} (click to add):</small>
                        <div className="ux-res-kws">
                          {selectedKeywords.map((kw) => (
                            <button key={kw} type="button" className="ux-kw-btn" onClick={() => addSkill(kw)}>+ {kw}</button>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="ux-res-grid2">
                    <div className="ux-res-field">
                      <label htmlFor="res-fw">{isSci ? 'Technologies / Frameworks *' : 'Domain Expertise *'}</label>
                      <input id="res-fw" className="ux-input" value={form.skills_frameworks} onChange={setField('skills_frameworks')} placeholder={isSci ? 'React, Flask, Node.js, PostgreSQL' : 'GST Filing, Budgeting, Digital Campaigns, HR Ops'} />
                    </div>
                    <div className="ux-res-field">
                      <label htmlFor="res-tools">{isSci ? 'Developer Tools *' : 'Software & Tools *'}</label>
                      <input id="res-tools" className="ux-input" value={form.skills_tools} onChange={setField('skills_tools')} placeholder={isSci ? 'VS Code, Git, GitHub, Docker' : 'MS Excel, Tally Prime, PowerPoint, Google Analytics'} />
                    </div>
                  </div>

                  <details className="ux-res-opt" style={{ marginTop: 8 }}>
                    <summary style={{ cursor: 'pointer', fontWeight: 700, padding: '8px 0' }}>
                      Optional Sections (Links, Relevant Coursework, Experience, Leadership)
                    </summary>
                    <div style={{ display: 'grid', gap: 12, marginTop: 8 }}>
                      <div className="ux-res-grid2">
                        <div className="ux-res-field" style={{ marginBottom: 0 }}>
                          <label htmlFor="res-li">LinkedIn URL (Optional)</label>
                          <input id="res-li" className="ux-input" value={form.linkedin} onChange={setField('linkedin')} placeholder="linkedin.com/in/username" />
                        </div>
                        <div className="ux-res-field" style={{ marginBottom: 0 }}>
                          <label htmlFor="res-gh">GitHub / Portfolio URL (Optional)</label>
                          <input id="res-gh" className="ux-input" value={form.github} onChange={setField('github')} placeholder="github.com/username" />
                        </div>
                      </div>

                      <div className="ux-res-field" style={{ marginBottom: 0 }}>
                        <label htmlFor="res-cw">Relevant Coursework (Optional, comma-separated)</label>
                        <input id="res-cw" className="ux-input" value={form.coursework} onChange={setField('coursework')} placeholder={isSci ? 'Data Structures, DBMS, Algorithms, Operating Systems' : 'Financial Accounting, Business Statistics, Marketing Management, Taxation'} />
                      </div>

                      <div className="ux-res-group" style={{ marginBottom: 0 }}>
                        <div className="ux-res-ghead">
                          <b>Experience / Internships (Optional)</b>
                          <button type="button" className="ux-kw-btn" onClick={() => addList('experience_items', EMPTY_EXP)}>+ Add experience</button>
                        </div>
                        {form.experience_items.map((ex, i) => (
                          <div key={i} className="ux-res-box">
                            <div className="ux-res-grid2" style={{ marginBottom: 8 }}>
                              <input className="ux-input" placeholder="Company name" value={ex.company} onChange={(e) => updateList('experience_items', i, 'company', e.target.value)} />
                              <input className="ux-input" placeholder="Duration (May 2026 – Jul 2026)" value={ex.duration} onChange={(e) => updateList('experience_items', i, 'duration', e.target.value)} />
                              <input className="ux-input" placeholder="Role title" value={ex.role} onChange={(e) => updateList('experience_items', i, 'role', e.target.value)} />
                              <input className="ux-input" placeholder="City, State" value={ex.location} onChange={(e) => updateList('experience_items', i, 'location', e.target.value)} />
                            </div>
                            <textarea className="ux-input" rows={3} placeholder="Key achievements (one bullet per line)..." value={ex.bullets} onChange={(e) => updateList('experience_items', i, 'bullets', e.target.value)} />
                            <button type="button" className="ux-res-del" onClick={() => removeList('experience_items', i)}>Remove</button>
                          </div>
                        ))}
                      </div>

                      <div className="ux-res-group" style={{ marginBottom: 0 }}>
                        <div className="ux-res-ghead">
                          <b>Leadership / Extracurricular &amp; Certifications (Optional)</b>
                          <button type="button" className="ux-kw-btn" onClick={() => addList('leadership_items', EMPTY_LEAD)}>+ Add activity</button>
                        </div>
                        {form.leadership_items.map((ld, i) => (
                          <div key={i} className="ux-res-box">
                            <div className="ux-res-grid2" style={{ marginBottom: 8 }}>
                              <input className="ux-input" placeholder="Organization / Club" value={ld.org} onChange={(e) => updateList('leadership_items', i, 'org', e.target.value)} />
                              <input className="ux-input" placeholder="Duration" value={ld.duration} onChange={(e) => updateList('leadership_items', i, 'duration', e.target.value)} />
                              <input className="ux-input" placeholder="Role / Achievement" value={ld.title} onChange={(e) => updateList('leadership_items', i, 'title', e.target.value)} />
                              <input className="ux-input" placeholder="College / City" value={ld.location} onChange={(e) => updateList('leadership_items', i, 'location', e.target.value)} />
                            </div>
                            <textarea className="ux-input" rows={2} placeholder="Impact bullets..." value={ld.bullets} onChange={(e) => updateList('leadership_items', i, 'bullets', e.target.value)} />
                            <button type="button" className="ux-res-del" onClick={() => removeList('leadership_items', i)}>Remove</button>
                          </div>
                        ))}
                      </div>
                    </div>
                  </details>
                </>
              )}

              {error && <p className="ux-res-err" role="alert">{error}</p>}

              <div className="ux-res-actions">
                <button type="submit" className="gz-btn blue" disabled={busy}>
                  {busy ? 'Analysing…' : 'Check ATS Score'}
                </button>
                {tab === 'build' && (
                  <button type="button" className="gz-btn ghost" disabled={pdfBusy} onClick={downloadPdf}>
                    {pdfBusy ? 'Generating PDF…' : 'Download Resume PDF'}
                  </button>
                )}
                <Link className="gz-btn ghost" to="/apply">Apply on UpStep →</Link>
              </div>
            </form>

            <aside className="ux-card ux-res-side" aria-label="ATS Check Report and Preview">
              {tab === 'build' && (
                <div className="ux-tabs-line" style={{ marginBottom: 14, marginTop: 0 }}>
                  <button type="button" className={`ux-tab-link ${rightView === 'preview' ? 'on' : ''}`} onClick={() => setRightView('preview')}>
                    Live Preview
                  </button>
                  <button type="button" className={`ux-tab-link ${rightView === 'ats' ? 'on' : ''}`} onClick={() => setRightView('ats')}>
                    ATS Breakdown {result ? `(${result.score})` : ''}
                  </button>
                </div>
              )}

              {tab === 'build' && rightView === 'preview' ? (
                <LivePaper form={form} isSci={isSci} />
              ) : result ? (
                <AtsReport result={result} addSkill={addSkill} canAddSkill={tab === 'build'} />
              ) : (
                <div className="ux-res-empty">
                  <h3>Instant ATS Resume Check</h3>
                  <p>Upload your existing PDF or paste text—no sign-in needed—to see your <b>0–100 ATS score</b>, section breakdown, issues found, and recommended fixes for <b>{form.role}</b>.</p>
                  {selectedKeywords.length > 0 && (
                    <div style={{ marginTop: 12 }}>
                      <small><b>Top keywords for {form.role}:</b></small>
                      <div className="ux-res-kws" style={{ marginTop: 6 }}>
                        {selectedKeywords.slice(0, 12).map((kw) => <span key={kw} className="ux-kw-tag">{kw}</span>)}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </aside>
          </div>
        )}
      </section>
    </UxPage>
  )
}
