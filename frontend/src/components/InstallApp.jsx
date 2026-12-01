import { useEffect, useState } from 'react'

// "Install app" button. Android/desktop Chrome: real install prompt. iPhone Safari: shows the two-tap steps. Hidden once installed.
export default function InstallApp() {
  const [evt, setEvt] = useState(null)
  const [tip, setTip] = useState(false)
  const standalone = typeof window !== 'undefined' && (window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone)
  const ios = typeof navigator !== 'undefined' && /iPad|iPhone|iPod/.test(navigator.userAgent)
  useEffect(() => {
    const h = (e) => { e.preventDefault(); setEvt(e) }
    const done = () => setEvt(null)
    window.addEventListener('beforeinstallprompt', h)
    window.addEventListener('appinstalled', done)
    return () => { window.removeEventListener('beforeinstallprompt', h); window.removeEventListener('appinstalled', done) }
  }, [])
  if (standalone || (!evt && !ios)) return null
  const click = async () => {
    if (evt) { evt.prompt(); await evt.userChoice; setEvt(null) } else setTip(!tip)
  }
  return (
    <span style={{ position: 'relative' }}>
      <button className="gz-btn ghost sm" onClick={click}>📲 Install app</button>
      {tip && <span className="gz-card" style={{ position: 'absolute', right: 0, top: '110%', width: 230, padding: 12, zIndex: 20, fontSize: '.9rem' }}>Tap <b>Share ⬆</b>, then <b>Add to Home Screen</b>.</span>}
    </span>
  )
}
