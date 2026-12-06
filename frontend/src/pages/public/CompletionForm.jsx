import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../api'
import { usePageTitle } from '../../components/Public'
import { UxPage } from '../../components/UxShell'
import { Async, Err, Field, useAction, useFetch } from '../../components/ui'

export default function CompletionForm() {
  usePageTitle('Internship Completion Form')
  const { token } = useParams()
  const st = useFetch(`/applicant/${token}/completion-form`)
  const { busy, error, run } = useAction()
  const [f, setF] = useState({ name: '', email: '', role: '', duration: '', payment_ref: '' })
  const [paid, setPaid] = useState(false)
  const [certNo, setCertNo] = useState(null)

  useEffect(() => {
    if (st.data) {
      setF((prev) => ({
        ...prev,
        name: prev.name || st.data.name || '',
        email: prev.email || st.data.email || '',
        role: prev.role || st.data.role || '',
        duration: prev.duration || st.data.duration || '',
      }))
      if (st.data.cert_no) setCertNo(st.data.cert_no)
    }
  }, [st.data])

  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    if (!paid) return
    const r = await run(() => api(`/applicant/${token}/completion-form`, { method: 'POST', body: f }))
    if (r?.cert_no) setCertNo(r.cert_no)
  }

  return (
    <UxPage narrow>
      <h1 className="ux-h2" style={{ marginTop: 8 }}>Internship Completion Form</h1>
      <p className="ux-lead">Congratulations on completing all your tasks and your internship! Fill in your details, complete Scan &amp; Pay, and submit to receive your official Completion Letter.</p>
      <Async state={st}>
        {(d) => certNo ? (
          <div className="gz-card" style={{ marginTop: 16 }}>
            <h2 style={{ margin: '0 0 8px' }}>🎓 Your Completion Letter is Ready!</h2>
            <p className="ux-lead" style={{ margin: '0 0 14px' }}>
              Your Completion Letter &amp; Certificate (No. <b>{certNo}</b>) has been generated and sent to your email.
            </p>
            <div className="ux-row">
              <Link className="gz-btn blue" to={`/certificate/${certNo}`}>View Completion Letter</Link>
              <Link className="gz-btn ghost" to={`/verify/${certNo}`}>Verify page</Link>
            </div>
          </div>
        ) : (
          <form className="ux-form" onSubmit={submit} style={{ marginTop: 14 }}>
            <Err>{error}</Err>
            <Field label="Name"><input className="gz-input" value={f.name} onChange={set('name')} required maxLength={120} /></Field>
            <Field label="Email ID"><input className="gz-input" type="email" value={f.email} onChange={set('email')} required maxLength={160} /></Field>
            <div className="grid2">
              <Field label="Role"><input className="gz-input" value={f.role} onChange={set('role')} required maxLength={120} /></Field>
              <Field label="Duration"><input className="gz-input" value={f.duration} onChange={set('duration')} required maxLength={60} /></Field>
            </div>
            <div className="gz-card" style={{ margin: '10px 0', padding: 16 }}>
              <h3 style={{ margin: '0 0 6px' }}>Scan &amp; Pay</h3>
              <p className="small muted" style={{ margin: '0 0 12px' }}>
                Scan the QR code with any UPI app or pay to UPI ID <b>{d.upi_id}</b> ({d.upi_name}), then enter your transaction / UTR reference ID below.
              </p>
              <div style={{ display: 'flex', alignItems: 'center', gap: 16, flexWrap: 'wrap', marginBottom: 12 }}>
                <img
                  src={`https://api.qrserver.com/v1/create-qr-code/?size=140x140&data=${encodeURIComponent(`upi://pay?pa=${d.upi_id}&pn=${d.upi_name}`)}`}
                  alt="Scan and Pay UPI QR Code"
                  width="140"
                  height="140"
                  style={{ borderRadius: 12, border: '1px solid var(--line)', background: '#fff', padding: 6 }}
                />
                <div className="small">
                  <div><b>UPI ID:</b> {d.upi_id}</div>
                  <div><b>Payee:</b> {d.upi_name}</div>
                </div>
              </div>
              <Field label="UPI Transaction / UTR Reference ID">
                <input className="gz-input" value={f.payment_ref} onChange={set('payment_ref')} placeholder="e.g. 432198765432" required maxLength={120} />
              </Field>
              <label className="consent" style={{ marginTop: 6 }}>
                <input type="checkbox" checked={paid} onChange={(e) => setPaid(e.target.checked)} required />
                <span>I confirm I have completed Scan &amp; Pay and entered the transaction reference above.</span>
              </label>
            </div>
            <button className="gz-btn blue block" disabled={busy || !paid || !f.payment_ref.trim()}>
              {busy ? 'Submitting…' : 'Submit & get Completion Letter'}
            </button>
          </form>
        )}
      </Async>
    </UxPage>
  )
}
