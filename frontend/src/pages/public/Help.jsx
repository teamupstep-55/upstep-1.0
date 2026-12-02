import { Link } from 'react-router-dom'
import { useSite } from '../../auth'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'

const QA = [
  ['How do I apply?', 'Pick your field, add your details, upload your resume and set a password. You land on your dashboard right away, where the test is waiting.'],
  ['How does the online assessment work?', 'It has 30 basic multiple-choice questions and you get 30 seconds for each. You need 21 correct answers to qualify. You have 3 attempts; after the third you can try again after 2 days.'],
  ['When do I get my offer letter?', 'The day after you qualify. It appears on your dashboard and we also email you. It states your name, role, date and internship length (1, 3, 4 or 6 months).'],
  ['What happens in training?', 'After you accept the offer, training starts. Weeks unlock one after another, with classes, tasks and mentor feedback. A 1-month internship has 2 training weeks, the others have 4.'],
  ['When does the real-time project open?', 'The moment you finish the last training week. You see only the project for your own internship length, with instructions.'],
  ['How do I submit my project?', 'Push your work to GitHub (Commerce interns can also share a Drive, Docs, Sheets, Notion or Canva link) and paste the link on your dashboard.'],
  ['How do I get my completion certificate?', 'When your project is approved, the certificate appears on your dashboard. It has a number and QR code, and anyone can check it on our verify page.'],
  ['What if I fail the test?', 'You can retry. Revise the basics and use your remaining attempts; after all 3 are used, the next set of attempts opens after 2 days.'],
]

export default function Help() {
  const site = useSite()
  usePageTitle('Help')
  return (
    <UxPage narrow>
      <h1 className="ux-h2" style={{ marginTop: 16 }}>Good to know</h1>
      <p className="ux-lead">Quick answers before you apply.</p>
      <div className="ux-faq">{QA.map(([q, a]) => <details key={q}><summary>{q}</summary><p>{a}</p></details>)}</div>
      <div className="ux-row"><Link className="gz-btn blue" to="/apply">Apply now</Link>{site.contact_email && <a className="gz-btn ghost" href={`mailto:${site.contact_email}`}>Email us</a>}</div>
    </UxPage>
  )
}
