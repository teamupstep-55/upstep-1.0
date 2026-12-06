import { useEffect, useState } from 'react'

// Light / dark theme (same switch as the mobile demo). Saved on the device; the first visit follows the phone's setting.
const KEY = 'upstep-theme-v3'
const EVT = 'upstep-theme-change'
const initial = () => {
  try { const v = localStorage.getItem(KEY); if (v === 'light' || v === 'dark') return v } catch { /* private mode */ }
  return 'light'
}

export function useTheme() {
  const [theme, setTheme] = useState(initial)
  useEffect(() => {
    document.documentElement.dataset.theme = theme
    const m = document.querySelector('meta[name="theme-color"]')
    if (m) m.setAttribute('content', theme === 'dark' ? '#0b0f1c' : '#f6f8fd')
    try { localStorage.setItem(KEY, theme) } catch { /* ignore */ }
  }, [theme])
  useEffect(() => {
    const onSync = (e) => { if (e.detail === 'light' || e.detail === 'dark') setTheme(e.detail) }
    window.addEventListener(EVT, onSync)
    return () => window.removeEventListener(EVT, onSync)
  }, [])
  const toggle = () => setTheme((t) => {
    const next = t === 'dark' ? 'light' : 'dark'
    window.dispatchEvent(new CustomEvent(EVT, { detail: next }))
    return next
  })
  return [theme, toggle]
}

export function ThemeToggle({ showLabel = false }) {
  const [theme, toggle] = useTheme()
  return (
    <button type="button" className={showLabel ? 'btn ghost sm ux-theme-btn' : 'ux-ic'} onClick={toggle} aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'} title={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}>
      {theme === 'dark'
        ? <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" /></svg>
        : <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></svg>}
      {showLabel && <span>{theme === 'dark' ? 'Light mode' : 'Dark mode'}</span>}
    </button>
  )
}
