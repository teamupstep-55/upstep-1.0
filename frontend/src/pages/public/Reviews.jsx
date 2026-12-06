import { useState } from 'react'
import { Link } from 'react-router-dom'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'

export const STUDENT_REVIEWS = [
  ['internship', 'Full Stack Developer · 3 mo', 'Weekly tasks kept me consistent. Pushing updates to my GitHub repo every week built a real portfolio.'],
  ['internship', 'Data Analyst · 4 mo', 'Clean dashboard with clear weekly milestones. Working on real datasets felt very different from college labs.'],
  ['internship', 'Backend Developer (Python) · 3 mo', 'Loved the GitHub workflow from Day 1 to final README review. Everything was structured and easy to follow.'],
  ['internship', 'Software Engineer Intern · 6 mo', 'The 6-month project gave me enough time to build APIs, tests, and deploy a complete app.'],
  ['internship', 'Digital Marketing · 1 mo', 'Even for a 1-month track, weekly tasks and deliverables made the internship practical and focused.'],
  ['internship', 'Frontend Developer · 3 mo', 'Getting feedback on weekly commits helped me fix UI responsiveness issues early.'],
  ['internship', 'UI/UX Designer · 3 mo', 'Submitting weekly links and documenting the final work made my case study ready for interviews.'],
  ['internship', 'Data Analyst · 3 mo', 'No confusing clutter—just weekly tasks, GitHub/work updates, and a clear path to the verified certificate.'],
  ['internship', 'Full Stack Developer · 4 mo', 'The final submission check for a proper README forced me to document my architecture properly.'],
  ['internship', 'Software Engineer Intern · 3 mo', 'QR-verified completion certificate arrived right after my final project review was approved.'],
  ['mentorship', 'Python Mentorship', '1-on-1 mentor feedback in chat saved hours when I got stuck on OOP and API error handling.'],
  ['mentorship', 'SQL Mentorship', 'Practicing joins and query optimization with mentor review made technical rounds much easier.'],
  ['mentorship', 'Software Engineer Mentorship', 'Daily stand-ups and code review notes taught me how real engineering teams communicate.'],
  ['mentorship', 'Data Analyst Mentorship', 'Mentor tips on cleaning messy CSVs and structuring dashboards improved my final project quality.'],
  ['mentorship', 'Marketing Mentorship', 'Optional mentorship helped me turn rough campaign ideas into measurable weekly experiments.'],
  ['mentorship', 'Full Stack Mentorship', 'Having a mentor check my stand-up and GitHub progress each week kept me accountable without pressure.'],
  ['test', 'Online Assessment', '30 focused questions with a 20-second timer kept the test fair and fast—finished in 10 minutes.'],
  ['test', 'Qualification Result', 'Instant score right after submitting the test—no weeks of waiting to know if you qualified.'],
  ['test', 'Offer Letter Flow', 'Scored above 21 and received the official Offer Letter PDF on my dashboard and email the very next day.'],
  ['test', 'Application & Test', 'Applying took 3 minutes and the assessment tested practical basics rather than trick questions.'],
]

const FILTERS = [
  ['all', 'All (20)'],
  ['internship', 'Internship (10)'],
  ['mentorship', 'Mentorship (6)'],
  ['test', 'Test & Selection (4)'],
]

const PER_PAGE = 6

export function ReviewSection({ preview = false }) {
  const [filter, setFilter] = useState('all')
  const [page, setPage] = useState(1)

  const filtered = STUDENT_REVIEWS.filter(([cat]) => filter === 'all' || filter === cat)
  const totalPages = Math.max(1, Math.ceil(filtered.length / PER_PAGE))
  const safePage = Math.min(page, totalPages)
  const visible = filtered.slice((safePage - 1) * PER_PAGE, safePage * PER_PAGE)

  const pickFilter = (k) => {
    setFilter(k)
    setPage(1)
  }

  return (
    <section id="reviews" aria-label="Student reviews">
      <div className="ux-rev-head">
        <div>
          <h2 className="ux-h2">What interns say</h2>
          <p className="ux-lead">Short feedback from students across our internship, mentorship and assessment tracks.</p>
        </div>
        {preview && (
          <Link className="gz-btn ghost sm" to="/reviews">
            More reviews →
          </Link>
        )}
      </div>
      <div className="ux-chips">
        {FILTERS.map(([k, l]) => (
          <button key={k} type="button" className={`ux-chip ${filter === k ? 'on' : ''}`} aria-pressed={filter === k} onClick={() => pickFilter(k)}>{l}</button>
        ))}
      </div>
      <div className="ux-rev-grid">
        {visible.map(([cat, role, quote], idx) => (
          <article key={`${safePage}-${idx}`} className="ux-rev">
            <div className="ux-rev-top">
              <span className={`ux-rev-tag ${cat}`}>{cat === 'test' ? 'Assessment' : cat === 'mentorship' ? 'Mentorship' : 'Internship'}</span>
              <span className="ux-rev-stars" aria-label="5 out of 5">★★★★★</span>
            </div>
            <p className="ux-rev-q">“{quote}”</p>
            <div className="ux-rev-role">{role}</div>
          </article>
        ))}
      </div>
      <div className="ux-pag" role="navigation" aria-label="Reviews pagination">
        <button type="button" className="gz-btn ghost sm" disabled={safePage <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}>
          ← Prev
        </button>
        <div className="ux-pag-pages">
          {Array.from({ length: totalPages }, (_, i) => i + 1).map((n) => (
            <button
              key={n}
              type="button"
              className={`ux-pag-num ${n === safePage ? 'on' : ''}`}
              aria-current={n === safePage ? 'page' : undefined}
              onClick={() => setPage(n)}
            >
              {n}
            </button>
          ))}
        </div>
        <button type="button" className="gz-btn ghost sm" disabled={safePage >= totalPages} onClick={() => setPage((p) => Math.min(totalPages, p + 1))}>
          Next →
        </button>
        {preview && (
          <Link className="gz-btn blue sm" to="/reviews" style={{ marginLeft: 'auto' }}>
            More reviews →
          </Link>
        )}
      </div>
    </section>
  )
}

export default function Reviews() {
  usePageTitle('Intern Reviews')
  return (
    <UxPage>
      <ReviewSection />
      <div className="ux-cta" style={{ marginTop: 28 }}>
        <div><h2>Ready to start?</h2><p>Apply in three minutes and take the online assessment from your dashboard.</p></div>
        <Link className="gz-btn" to="/apply">Apply now</Link>
      </div>
    </UxPage>
  )
}
