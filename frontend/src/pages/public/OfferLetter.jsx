// The offer letter, drawn on the company letterhead template (navy header + wave, logo, To block, signature, navy footer).
const dt = (iso) => new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })

export default function OfferLetter({ offer, internship }) {
  const L = offer.letter
  const first = offer.name.split(' ')[0]
  const months = `${offer.months} month${offer.months > 1 ? 's' : ''}`
  return (
    <div className="gz-letter-wrap">
      <div className="letter" role="document" aria-label="Offer letter">
        <svg className="hd" viewBox="0 0 600 90" preserveAspectRatio="none" aria-hidden="true">
          <path d="M214 0 H600 V76 H312 C262 76 246 36 214 0 Z" fill="#174a74" />
          <path d="M200 0 H222 C250 40 268 70 322 78 H296 C240 74 222 38 200 0 Z" fill="#3a9bdc" />
        </svg>
        <div className="logo">
          <svg viewBox="0 0 60 60" style={{ width: '9.5cqw' }} aria-hidden="true">
            <circle cx="30" cy="30" r="26" fill="none" stroke="#174a74" strokeWidth="4" />
            <text x="30" y="40" textAnchor="middle" fontSize="30" fontWeight="700" fill="#174a74" fontFamily="Georgia, serif">{(L.company || 'U')[0].toUpperCase()}</text>
          </svg>
          <span className="nm">{L.company}</span>
          {L.tagline && <span className="sl">{L.tagline}</span>}
        </div>
        <div className="ct">
          {L.email && <div>{L.email}<i>✉</i></div>}
          {L.address && <div>{L.address}<i>⌂</i></div>}
          {L.phone && <div>{L.phone}<i>☎</i></div>}
        </div>

        <div className="bd">
          <div className="to">
            To<br /><span className="n">{offer.name}</span><br />Intern applicant
            {offer.college && <div className="row"><b>A</b><span>{offer.college}</span></div>}
            <div className="row"><b>W</b><span>{offer.email}</span></div>
            {offer.phone && <div className="row"><b>P</b><span>{offer.phone}</span></div>}
          </div>
          <div className="meta"><span>Date: {dt(offer.issued_at)}</span><span>Ref: {offer.ref}</span></div>
          <p className="subj">Offer of Internship: {offer.role}</p>
          <p>Dear {first},</p>
          <p>Congratulations! We are happy to offer you an internship as <b>{offer.role}</b> at <b>{L.company}</b> for <b>{months}</b>, based on your result in our online test.</p>
          <p>Your internship starts the day you accept this offer on your dashboard{internship ? <> and ends by <b>{dt(internship.complete_by)}</b></> : null}. Your project will be shared there. Finish it and submit your link.</p>
          <p>We look forward to working with you.</p>
        </div>

        <div className="sig">
          <div className="hand">{L.signatory}</div>
          <b>{L.signatory}</b>
          <span>{L.signatory_title}</span>
        </div>
        <svg className="ft" viewBox="0 0 600 40" preserveAspectRatio="none" aria-hidden="true">
          <path d="M0 10 H380 C402 10 410 34 436 40 H0 Z" fill="#174a74" />
          <path d="M372 10 C396 10 404 34 440 40 H420 C388 36 380 22 364 10 Z" fill="#3a9bdc" />
        </svg>
      </div>
    </div>
  )
}
