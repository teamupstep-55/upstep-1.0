import { Link } from 'react-router-dom'
import { useSite } from '../../auth'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'

const QA = [
  ['How do I apply?', 'Add your details, pick your internship role and duration, upload your resume and set a password.'],
  ['How does the online assessment work?', 'It has 30 multiple-choice questions and you get 30 seconds for each. You need 21 correct answers to qualify, with 2 attempts per day and a 24-hour retry wait.'],
  ['When do I get my offer letter?', 'Once shortlisted by the team, your formal Offer Letter PDF is emailed to you and appears on your dashboard.'],
  ['What happens after I accept the offer?', 'Your internship dashboard opens on Day 1: set up your public GitHub repo, track completed days on your progress calendar, and message your mentor anytime.'],
  ['Can students take optional mentorship?', 'Yes. Students can take mentorship if they want in Python, SQL, Software Engineer, Marketing or Data Analyst tracks.'],
  ['How do I submit my final project?', 'On the final day of your internship, submit your public GitHub repository link with a proper README.md file.'],
  ['How do I get my completion certificate?', 'When your project is approved, the certificate appears on your dashboard with a verifiable QR code.'],
  ['Who do I contact for help?', 'Email team.upstep@gmail.com anytime for assistance.'],
]

export default function Help() {
  const site = useSite()
  usePageTitle('Help')
  return (
    <UxPage narrow>
      <h1 className="ux-h2" style={{ marginTop: 16 }}>Good to know</h1>
      <p className="ux-lead">Quick answers before you apply.</p>
      <div className="ux-faq">{QA.map(([q, a]) => <details key={q}><summary>{q}</summary><p>{a}</p></details>)}</div>
      <div className="ux-row"><Link className="gz-btn blue" to="/apply">Apply now</Link>{site.contact_email && <a className="gz-btn ghost" href={`mailto:team.upstep@gmail.com`}>Email us</a>}</div>
    </UxPage>
  )
}
