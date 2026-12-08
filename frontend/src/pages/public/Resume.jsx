import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api'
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

export default function Resume() {
  usePageTitle('Resume Builder & Checker')
  const [mode, setMode] = useState('builder')
  const [roles, setRoles] = useState([])
  const [form, setForm] = useState(INITIAL_FORM)
  const [pasteText, setPasteText] = useState('')
  const [file, setFile] = useState(null)
  const [busy, setBusy] = useState(false)
  const [pdfBusy, setPdfBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  useEffect(() => {
    let alive = true
    api('/resume/roles')
      .then((d) => {
        if (!alive) return
        setRoles(d.roles || [])
      })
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

  const updateList = (listKey, idx, key, val) => {
    setForm((prev) => {
      const next = prev[listKey].map((item, i) => (i === idx ? { ...item, [key]: val } : item))
      return { ...prev, [listKey]: next }
    })
  }
  const addList = (listKey, template) => {
    setForm((prev) => ({ ...prev, [listKey]: [...prev[listKey], { ...template }] }))
  }
  const removeList = (listKey, idx) => {
    setForm((prev) => ({ ...prev, [listKey]: prev[listKey].filter((_, i) => i !== idx) }))
  }

  const addSkill = (kw) => {
    setForm((prev) => {
      const existing = prev.skills.split(',').map((s) => s.trim()).filter(Boolean)
      if (existing.some((s) => s.toLowerCase() === kw.toLowerCase())) return prev
      return { ...prev, skills: [...existing, kw].join(', ') }
    })
  }

  const validateCompulsory = () => {
    if (!form.name.trim()) return 'Enter your Full Name (required).'
    if (!form.location.trim()) return 'Enter your City / Location (required).'
    if (!form.email.trim()) return 'Enter your Email (required).'
    if (!form.phone.trim()) return 'Enter your Phone number (required).'
    const hasEdu = form.education_items.some((e) => e.school.trim() && e.degree.trim())
    if (!hasEdu) return 'Add at least 1 Education entry (College/University and Degree).'
    const hasProj = form.project_items.some((p) => p.title.trim() && p.bullets.trim())
    if (!hasProj) return 'Add at least 1 Project with its title and bullet description.'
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
      if (mode === 'upload') {
        const fd = new FormData()
        fd.append('role', form.role)
        if (file) fd.append('file', file)
        else fd.append('resume_text', pasteText)
        res = await api('/resume/check', { method: 'POST', form: fd })
      } else {
        res = await api('/resume/check', { method: 'POST', body: form })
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
    if (bad) {
      setError(bad)
      return
    }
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

  const scoreTone = !result ? '' : result.score >= 75 ? 'ok' : result.score >= 45 ? 'mid' : 'low'
  const isSci = form.category === 'cs'

  return (
    <UxPage>
      <section aria-label="Resume Builder and Keyword Checker">
        <span className="pill"><i />Jake&apos;s ATS Template · Science &amp; Commerce</span>
        <h1 className="ux-h1">Build &amp; check your <span>resume</span></h1>
        <p className="ux-lead">
          Score your resume against the exact skills needed on UpStep, fill your compulsory Science or Commerce details plus optional sections, and download a crisp Jake&apos;s Resume PDF.
        </p>

        <div className="ux-chips" style={{ marginTop: 18 }}>
          <button type="button" className={`ux-chip ${mode === 'builder' ? 'on' : ''}`} onClick={() => { setMode('builder'); setError('') }}>
            Create &amp; Generate PDF (Jake Template)
          </button>
          <button type="button" className={`ux-chip ${mode === 'upload' ? 'on' : ''}`} onClick={() => { setMode('upload'); setError('') }}>
            Check Existing PDF / Text
          </button>
        </div>

        <div className="ux-res-layout">
          <form className="ux-card ux-res-form" onSubmit={runCheck} noValidate>
            <div className="ux-res-grid2" style={{ marginBottom: 12 }}>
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

            {mode === 'upload' ? (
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

                {/* Compulsory Education */}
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

                {/* Compulsory Projects */}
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
                      <textarea className="ux-input" rows={3} placeholder="One bullet per line (start with action verbs: Built, Analyzed, Deployed...)" value={pr.bullets} onChange={(e) => updateList('project_items', i, 'bullets', e.target.value)} />
                      {form.project_items.length > 1 && (
                        <button type="button" className="ux-res-del" onClick={() => removeList('project_items', i)}>Remove</button>
                      )}
                    </div>
                  ))}
                </div>

                {/* Compulsory Skills (Science vs Commerce) */}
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

                {/* Optional Sections */}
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
                      <label htmlFor="res-cw">Relevant Coursework (Optional, comma-separated for 4-column Jake grid)</label>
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
                {busy ? 'Checking…' : 'Check Resume Score'}
              </button>
              {mode === 'builder' && (
                <button type="button" className="gz-btn ghost" disabled={pdfBusy} onClick={downloadPdf}>
                  {pdfBusy ? 'Generating PDF…' : 'Generate Jake PDF'}
                </button>
              )}
              <Link className="gz-btn ghost" to="/apply">Apply on UpStep →</Link>
            </div>
          </form>

          <aside className="ux-card ux-res-side" aria-label="Keyword Check Results">
            {!result ? (
              <div className="ux-res-empty">
                <h3>Ready to check</h3>
                <p>Fill your compulsory details (or upload an existing PDF), choose <b>{form.role}</b>, and click <b>Check Resume Score</b> to match your keywords against UpStep&apos;s screening.</p>
                {selectedKeywords.length > 0 && (
                  <div style={{ marginTop: 12 }}>
                    <small><b>Top keywords for {form.role}:</b></small>
                    <div className="ux-res-kws" style={{ marginTop: 6 }}>
                      {selectedKeywords.slice(0, 12).map((kw) => <span key={kw} className="ux-kw-tag">{kw}</span>)}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div>
                <div className={`ux-res-score ${scoreTone}`}>
                  <div>
                    <small>Match score for {result.role}</small>
                    <b>{result.score}%</b>
                  </div>
                  <span>{result.word_count} words</span>
                </div>

                <div className="ux-res-sec">
                  <h4>Matched keywords ({result.matched_keywords.length})</h4>
                  <div className="ux-res-kws">
                    {result.matched_keywords.length === 0
                      ? <span className="muted">None matched yet.</span>
                      : result.matched_keywords.map((kw) => <span key={kw} className="ux-kw-tag ok">✓ {kw}</span>)}
                  </div>
                </div>

                <div className="ux-res-sec">
                  <h4>Missing keywords ({result.missing_keywords.length})</h4>
                  <div className="ux-res-kws">
                    {result.missing_keywords.length === 0
                      ? <span className="ux-kw-tag ok">All target keywords covered!</span>
                      : result.missing_keywords.map((kw) => (
                        mode === 'builder'
                          ? <button key={kw} type="button" className="ux-kw-tag miss" onClick={() => addSkill(kw)}>+ {kw}</button>
                          : <span key={kw} className="ux-kw-tag miss">{kw}</span>
                      ))}
                  </div>
                </div>

                <div className="ux-res-sec">
                  <h4>ATS section checks</h4>
                  <ul className="ux-res-checks">
                    {result.checks.map((c) => (
                      <li key={c.label} className={c.ok ? 'ok' : 'miss'}>
                        <span>{c.ok ? '✓' : '○'}</span> {c.label}
                      </li>
                    ))}
                  </ul>
                </div>

                {result.tips.length > 0 && (
                  <div className="ux-res-sec">
                    <h4>Suggestions</h4>
                    <ul className="ux-res-tips">
                      {result.tips.map((t) => <li key={t}>{t}</li>)}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </aside>
        </div>
      </section>
    </UxPage>
  )
}
