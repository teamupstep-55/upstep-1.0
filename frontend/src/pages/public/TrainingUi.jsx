// Progress ring used on the Path page and on the intern dashboard (same ring as the mobile demo).
export function TrainingRing({ done, total, size = 170 }) {
  const r = 72, c = 2 * Math.PI * r
  return (
    <div className="ux-ringw" role="img" aria-label={`${done} of ${total} training weeks done`}>
      <svg width={size} height={size} viewBox="0 0 170 170" aria-hidden="true">
        <defs><linearGradient id="uxg"><stop offset="0" stopColor="#4338ca" /><stop offset="1" stopColor="#0f9fb0" /></linearGradient></defs>
        <circle className="bg" cx="85" cy="85" r={r} fill="none" strokeWidth="12" />
        <circle className="fg" cx="85" cy="85" r={r} fill="none" strokeWidth="12" strokeDasharray={c} strokeDashoffset={c * (1 - Math.min(1, done / Math.max(1, total)))} />
      </svg>
      <div className="ux-rt"><b>{done}</b><span>of {total} weeks</span></div>
    </div>
  )
}
