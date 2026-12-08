import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'

const CATEGORIES = [
  ['all', 'All remote', 'software engineer OR developer OR analyst OR designer OR marketing OR HR'],
  ['software', 'Software & Full Stack', 'Software Engineer OR Full Stack Developer'],
  ['frontend', 'Frontend & React', 'Frontend Developer React'],
  ['python', 'Python & Backend', 'Python Backend Developer'],
  ['data', 'Data Analyst', 'Data Analyst SQL'],
  ['uiux', 'UI/UX Designer', 'UI UX Designer Figma'],
  ['marketing', 'Digital Marketing', 'Digital Marketing SEO'],
  ['hr', 'HR & Operations', 'HR Operations Recruiter'],
]

const SOURCE_LABELS = {
  greenhouse: 'Pune / Tech Board',
  jobicy: 'Jobicy India',
  himalayas: 'Himalayas',
  remotive: 'Remotive',
  arbeitnow: 'Arbeitnow',
  linkedin: 'LinkedIn',
  google: 'Google Careers',
  curated: 'Featured',
}

const CACHE_KEY = 'upstep_jobs_cache_v1'
function readCachedJobs() {
  try {
    const raw = sessionStorage.getItem(CACHE_KEY)
    const parsed = raw ? JSON.parse(raw) : null
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export default function Jobs() {
  usePageTitle('Remote Jobs')
  const [cat, setCat] = useState('all')
  const [src, setSrc] = useState('all')
  const [q, setQ] = useState('')
  const [allJobs, setAllJobs] = useState(() => readCachedJobs())
  const [fetching, setFetching] = useState(() => readCachedJobs().length === 0)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    api('/jobs')
      .then((d) => {
        if (!alive) return
        const list = d.jobs || []
        setAllJobs(list)
        setError('')
        try { sessionStorage.setItem(CACHE_KEY, JSON.stringify(list)) } catch { /* ignore */ }
      })
      .catch((e) => {
        if (alive && !allJobs.length) setError(e.message)
      })
      .finally(() => {
        if (alive) setFetching(false)
      })
    return () => { alive = false }
  }, [])

  const filtered = useMemo(() => {
    const ql = q.trim().toLowerCase()
    return allJobs.filter((j) => {
      if (cat !== 'all' && j.category !== cat) return false
      const loc = (j.location || '').toLowerCase()
      const jt = (j.job_type || '').toLowerCase()
      if (src === 'pune' && !(loc.includes('pune') || jt === 'pune')) return false
      if (src === 'linkedin' && j.source !== 'linkedin') return false
      if (src === 'google' && j.source !== 'google') return false
      if (src === 'remote' && loc.includes('pune') && !loc.includes('remote')) return false
      if (ql && !`${j.title} ${j.company} ${j.description || ''} ${j.location || ''}`.toLowerCase().includes(ql)) return false
      return true
    })
  }, [allJobs, cat, src, q])

  const activeCat = CATEGORIES.find(([k]) => k === cat) || CATEGORIES[0]
  const queryText = encodeURIComponent(q.trim() || activeCat[2])
  const linkedInJobsUrl = `https://www.linkedin.com/jobs/search/?keywords=${queryText}&f_WT=2`
  const linkedInPostsUrl = `https://www.linkedin.com/search/results/content/?keywords=${encodeURIComponent(`${q.trim() || activeCat[1]} hiring remote`)}`
  const googleCareersUrl = `https://www.google.com/about/careers/applications/jobs/results/?q=${queryText}&employment_type=REMOTE`

  return (
    <UxPage>
      <section aria-label="Remote jobs header">
        <span className="pill"><i />Remote &amp; Pune opportunities</span>
        <h1 className="ux-h2" style={{ marginTop: 10 }}>Remote &amp; Pune Jobs</h1>
        <p className="ux-lead">Auto-synced Pune-based openings and remote-only jobs from Jobicy India, Himalayas, Remotive, Arbeitnow &amp; tech boards—plus 1-click LinkedIn &amp; Google Careers search.</p>

        <Link to="/jobs/resume" className="ux-sq" aria-label="Open Resume Builder and ATS checker">
          <span className="ux-sq-ico" aria-hidden="true">📄</span>
          <b>Resume</b>
          <small>Build &amp; ATS check</small>
        </Link>

        <div className="ux-jobs-quick">
          <a className="gz-btn blue sm" href={linkedInJobsUrl} target="_blank" rel="noopener noreferrer">
            LinkedIn Remote Jobs ↗
          </a>
          <a className="gz-btn ghost sm" href={linkedInPostsUrl} target="_blank" rel="noopener noreferrer">
            LinkedIn Hiring Posts (Remote) ↗
          </a>
          <a className="gz-btn ghost sm" href={googleCareersUrl} target="_blank" rel="noopener noreferrer">
            Google Careers Remote ↗
          </a>
        </div>

        <div className="ux-jobs-bar">
          <input
            className="gz-input"
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search role, company, or skill (e.g. Python, React, Figma)…"
            aria-label="Search remote jobs"
          />
          <select className="gz-input" value={src} onChange={(e) => setSrc(e.target.value)} aria-label="Filter source" style={{ maxWidth: 210 }}>
            <option value="all">All (Remote + Pune)</option>
            <option value="pune">Pune-based only</option>
            <option value="remote">Remote-only</option>
            <option value="linkedin">LinkedIn Jobs &amp; Posts</option>
            <option value="google">Google Careers</option>
          </select>
        </div>

        <div className="ux-chips">
          {CATEGORIES.map(([k, label]) => (
            <button key={k} type="button" className={`ux-chip ${cat === k ? 'on' : ''}`} aria-pressed={cat === k} onClick={() => setCat(k)}>
              {label}
            </button>
          ))}
        </div>
      </section>

      <section aria-label="Remote job listings" style={{ marginTop: 22 }}>
        {error ? (
          <div className="gz-err">{error}</div>
        ) : fetching && allJobs.length === 0 ? (
          <div className="ux-jobs-grid" aria-hidden="true">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="ux-job-card ux-job-skel">
                <i className="sk-sm" /><i className="sk-lg" /><i className="sk-md" />
              </div>
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="gz-card">
            <h3 style={{ margin: '0 0 6px' }}>No matching remote jobs found</h3>
            <p className="ux-lead" style={{ fontSize: 14, margin: 0 }}>
              Use the <b>LinkedIn Remote Jobs</b>, <b>LinkedIn Hiring Posts</b>, or <b>Google Careers Remote</b> buttons above to browse live openings for <b>{activeCat[1]}</b>.
            </p>
          </div>
        ) : (
          <div className="ux-jobs-grid">
            {filtered.map((j) => (
              <article key={j.id} className={`ux-job-card ${j.featured ? 'feat' : ''}`}>
                <div className="ux-rev-top">
                  <span className="ux-rev-tag">{SOURCE_LABELS[j.source] || 'Remote'}</span>
                  <span className="ux-job-loc">🌍 {j.location || 'Remote'}</span>
                </div>
                <h3>{j.title}</h3>
                <div className="ux-rev-role">{j.company}</div>
                {j.description && <p className="ux-job-desc">{j.description}</p>}
                <div style={{ marginTop: 'auto', paddingTop: 8 }}>
                  <a className="gz-btn blue sm" href={j.apply_url} target="_blank" rel="noopener noreferrer">
                    Apply / View ↗
                  </a>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <div className="ux-cta" style={{ marginTop: 32 }}>
        <div><h2>Want real project experience first?</h2><p>Apply to UpStep’s internship program to build a portfolio-ready GitHub project and certificate.</p></div>
        <Link className="gz-btn" to="/apply">Apply now</Link>
      </div>
    </UxPage>
  )
}