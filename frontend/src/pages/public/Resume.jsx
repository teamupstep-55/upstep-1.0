import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'

const INITIAL_FORM = {
  name: '',
  email: '',
  phone: '',
  location: '',
  role: 'Full Stack Developer',
  linkedin: '',
  github: '',
  summary: '',
  skills: '',
  projects: '',
  experience: '',
  education: '',
  certifications: '',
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
        const list = d.roles || []
        setRoles(list)
        if (list.length && !list.some((r) => r.title === form.role)) {
          setForm((prev) => ({ ...prev, role: list[0].title }))
        }
      })
      .catch(() => {})
    return () => { alive = false }
  }, [])

  const selectedKeywords = useMemo(() => {
    const hit = roles.find((r) => r.title === form.role)
    return hit ? hit.keywords : []
  }, [roles, form.role])

  const setField = (k) => (e) => setForm((prev) => ({ ...prev, [k]: e.target.value }))

  const addSkill = (kw) => {
    setForm((prev) => {
      const existing = prev.skills.split(',').map((s) => s.trim()).filter(Boolean)
      if (existing.some((s) => s.toLowerCase() === kw.toLowerCase())) return prev
      return { ...prev, skills: [...existing, kw].join(', ') }
    })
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
    if (!form.name.trim() || !form.email.trim()) {
      setError('Enter your Full Name and Email in the builder before generating a PDF.')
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

  return (
    <UxPage>
      <section aria-label="Resume Builder and Keyword Checker">
        <span className="pill"><i />ATS Keyword Checker &amp; PDF Generator</span>
        <h1 className="ux-h1">Build &amp; check your <span>resume</span></h1>
        <p className="ux-lead">
          Score your resume against the exact skills and keywords needed for {roles.length || 'our'} open roles on UpStep, fix missing keywords, and download an ATS-friendly PDF.
        </p>

        <div className="ux-chips" style={{ marginTop: 18 }}>
          <button type="button" className={`ux-chip ${mode === 'builder' ? 'on' : ''}`} onClick={() => { setMode('builder'); setError('') }}>
            Create &amp; Generate Resume
          </button>
          <button type="button" className={`ux-chip ${mode === 'upload' ? 'on' : ''}`} onClick={() => { setMode('upload'); setError('') }}>
            Check Existing PDF / Text
          </button>
        </div>

        <div className="ux-res-layout">
          <form className="ux-card ux-res-form" onSubmit={runCheck}>
            <div className="ux-res-role">
              <label htmlFor="res-role"><b>Target role on UpStep</b></label>
              <select id="res-role" className="ux-input" value={form.role} onChange={setField('role')}>
                {(roles.length ? roles : [{ title: form.role }]).map((r) => (
                  <option key={r.title} value={r.title}>{r.title}</option>
                ))}
              </select>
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
                <div className="ux-res-grid2">
                  <div className="ux-res-field">
                    <label htmlFor="res-name">Full name *</label>
                    <input id="res-name" className="ux-input" required value={form.name} onChange={setField('name')} placeholder="Aarav Sharma" />
                  </div>
                  <div className="ux-res-field">
                    <label htmlFor="res-email">Email *</label>
                    <input id="res-email" type="email" className="ux-input" required value={form.email} onChange={setField('email')} placeholder="aarav@example.com" />
                  </div>
                  <div className="ux-res-field">
                    <label htmlFor="res-phone">Phone</label>
                    <input id="res-phone" className="ux-input" value={form.phone} onChange={setField('phone')} placeholder="+91 98765 43210" />
                  </div>
                  <div className="ux-res-field">
                    <label htmlFor="res-loc">City / Location</label>
                    <input id="res-loc" className="ux-input" value={form.location} onChange={setField('location')} placeholder="Pune, India" />
                  </div>
                  <div className="ux-res-field">
                    <label htmlFor="res-gh">GitHub URL</label>
                    <input id="res-gh" className="ux-input" value={form.github} onChange={setField('github')} placeholder="https://github.com/username" />
                  </div>
                  <div className="ux-res-field">
                    <label htmlFor="res-li">LinkedIn URL</label>
                    <input id="res-li" className="ux-input" value={form.linkedin} onChange={setField('linkedin')} placeholder="https://linkedin.com/in/username" />
                  </div>
                </div>

                <div className="ux-res-field">
                  <label htmlFor="res-sum">Professional summary</label>
                  <textarea id="res-sum" className="ux-input" rows={2} value={form.summary} onChange={setField('summary')} placeholder="Final-year CS student skilled in React, Python, and REST APIs..." />
                </div>

                <div className="ux-res-field">
                  <label htmlFor="res-skills">Skills (comma-separated)</label>
                  <textarea id="res-skills" className="ux-input" rows={2} value={form.skills} onChange={setField('skills')} placeholder="React, JavaScript, Python, SQL, Git, GitHub" />
                  {selectedKeywords.length > 0 && (
                    <div className="ux-res-kwrow">
                      <small>Recommended for {form.role} (click to add):</small>
                      <div className="ux-res-kws">
                        {selectedKeywords.map((kw) => (
                          <button key={kw} type="button" className="ux-kw-btn" onClick={() => addSkill(kw)}>+ {kw}</button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                <div className="ux-res-field">
                  <label htmlFor="res-proj">Projects (one bullet per line)</label>
                  <textarea id="res-proj" className="ux-input" rows={4} value={form.projects} onChange={setField('projects')} placeholder="- Built a full-stack task tracker with React, Python Flask, and PostgreSQL&#10;- Deployed REST API with JWT authentication and automated pytest suite" />
                </div>

                <div className="ux-res-field">
                  <label htmlFor="res-exp">Experience / Internships</label>
                  <textarea id="res-exp" className="ux-input" rows={3} value={form.experience} onChange={setField('experience')} placeholder="- Web Development Intern at XYZ (May 2026 - Jul 2026): Implemented responsive UI components" />
                </div>

                <div className="ux-res-grid2">
                  <div className="ux-res-field">
                    <label htmlFor="res-edu">Education</label>
                    <textarea id="res-edu" className="ux-input" rows={2} value={form.education} onChange={setField('education')} placeholder="B.Tech in Computer Science, COEP (2023 - 2027)" />
                  </div>
                  <div className="ux-res-field">
                    <label htmlFor="res-cert">Certifications</label>
                    <textarea id="res-cert" className="ux-input" rows={2} value={form.certifications} onChange={setField('certifications')} placeholder="SQL & Python Foundations" />
                  </div>
                </div>
              </>
            )}

            {error && <p className="ux-res-err" role="alert">{error}</p>}

            <div className="ux-res-actions">
              <button type="submit" className="gz-btn blue" disabled={busy}>
                {busy ? 'Checking…' : 'Check Resume Score'}
              </button>
              {mode === 'builder' && (
                <button type="button" className="gz-btn ghost" disabled={pdfBusy} onClick={downloadPdf}>
                  {pdfBusy ? 'Generating PDF…' : 'Generate & Download PDF'}
                </button>
              )}
              <Link className="gz-btn ghost" to="/apply">Apply on UpStep →</Link>
            </div>
          </form>

          <aside className="ux-card ux-res-side" aria-label="Keyword Check Results">
            {!result ? (
              <div className="ux-res-empty">
                <h3>Ready to check</h3>
                <p>Fill in your resume or upload a PDF, choose your target role, and click <b>Check Resume Score</b> to see how well your keywords match UpStep&apos;s screening.</p>
                {selectedKeywords.length > 0 && (
                  <div style={{ marginTop: 12 }}>
                    <small><b>Top keywords for {form.role}:</b></small>
                    <div className="ux-res-kws" style={{ marginTop: 6 }}>
                      {selectedKeywords.slice(0, 10).map((kw) => <span key={kw} className="ux-kw-tag">{kw}</span>)}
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
