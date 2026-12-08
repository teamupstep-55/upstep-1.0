/* Class details + multi-course editor used by /courses/register and /courses/dashboard (UxPage look). */
export const DEFAULT_CATEGORIES = ['Coding & IT', 'Data Science & AI', 'Design & Creative', 'Digital Marketing', 'Spoken English',
  'IELTS & Foreign Languages', 'Competitive Exams', 'School Tuition', 'Commerce & Accounting', 'Music', 'Dance', 'Fitness & Yoga', 'Skills & Hobbies', 'Other']

export const blankClass = () => ({ name: '', category: '', area: '', address: '', phone: '', whatsapp: '', email: '', website: '', mode: 'offline', description: '' })
export const blankCourse = () => ({ title: '', duration: '', fee_min: '', fee_max: '', batch_timing: '' })

export function ClassFields({ value, onChange, categories = DEFAULT_CATEGORIES }) {
  const set = (k) => (e) => onChange({ ...value, [k]: e.target.value })
  return (
    <>
      <label className="gz-label">Class / institute name *</label>
      <input className="gz-input" value={value.name} onChange={set('name')} maxLength={120} placeholder="e.g. Bright Future Computer Classes" />
      <div className="ux-cf-2">
        <div>
          <label className="gz-label">Category *</label>
          <select className="gz-input" value={value.category} onChange={set('category')}>
            <option value="">Choose a category</option>
            {categories.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div>
          <label className="gz-label">Mode *</label>
          <select className="gz-input" value={value.mode} onChange={set('mode')}>
            <option value="offline">Offline (classroom)</option>
            <option value="online">Online</option>
            <option value="hybrid">Both</option>
          </select>
        </div>
        <div>
          <label className="gz-label">Location / area *</label>
          <input className="gz-input" value={value.area} onChange={set('area')} maxLength={60} placeholder="e.g. Kothrud, Pune" />
        </div>
        <div>
          <label className="gz-label">Phone *</label>
          <input className="gz-input" value={value.phone || ''} onChange={set('phone')} inputMode="tel" placeholder="10-digit mobile" />
        </div>
        <div>
          <label className="gz-label">WhatsApp</label>
          <input className="gz-input" value={value.whatsapp || ''} onChange={set('whatsapp')} inputMode="tel" placeholder="Optional" />
        </div>
        <div>
          <label className="gz-label">Website</label>
          <input className="gz-input" value={value.website || ''} onChange={set('website')} placeholder="Optional" />
        </div>
      </div>
      <label className="gz-label">Full address</label>
      <input className="gz-input" value={value.address || ''} onChange={set('address')} maxLength={240} placeholder="Optional" />
      <label className="gz-label">About your class</label>
      <textarea className="gz-input" rows={3} value={value.description || ''} onChange={set('description')} maxLength={2000} placeholder="Teachers, batch size, certificates, placements…" />
    </>
  )
}

export function CoursesEditor({ courses, onChange }) {
  const set = (i, k, v) => onChange(courses.map((c, j) => (j === i ? { ...c, [k]: v } : c)))
  return (
    <div style={{ display: 'grid', gap: 12 }}>
      {courses.map((c, i) => (
        <div className="ux-cf-course" key={i}>
          <div className="ux-rev-top">
            <span className="ux-rev-tag">Course {i + 1}</span>
            {courses.length > 1 && <button type="button" className="gz-btn ghost sm" onClick={() => onChange(courses.filter((_, j) => j !== i))}>Remove</button>}
          </div>
          <input className="gz-input" placeholder="Course name, e.g. Python for beginners" aria-label={`Course ${i + 1} name`} value={c.title} onChange={(e) => set(i, 'title', e.target.value)} maxLength={160} />
          <div className="ux-cf-2">
            <input className="gz-input" placeholder="Fee from (₹)" aria-label="Minimum fee" inputMode="numeric" value={c.fee_min ?? ''} onChange={(e) => set(i, 'fee_min', e.target.value)} />
            <input className="gz-input" placeholder="Fee to (₹)" aria-label="Maximum fee" inputMode="numeric" value={c.fee_max ?? ''} onChange={(e) => set(i, 'fee_max', e.target.value)} />
            <input className="gz-input" placeholder="Duration, e.g. 3 months" aria-label="Duration" value={c.duration || ''} onChange={(e) => set(i, 'duration', e.target.value)} maxLength={60} />
            <input className="gz-input" placeholder="Batch timing, e.g. Mon–Fri 6–8 pm" aria-label="Batch timing" value={c.batch_timing || ''} onChange={(e) => set(i, 'batch_timing', e.target.value)} maxLength={120} />
          </div>
        </div>
      ))}
      <div><button type="button" className="gz-btn ghost sm" onClick={() => onChange([...courses, blankCourse()])}>+ Add another course</button></div>
    </div>
  )
}