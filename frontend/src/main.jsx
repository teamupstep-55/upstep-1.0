import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import { AuthProvider } from './auth'
import { ToastProvider } from './components/ui'
import { PushPrompt } from './components/NotifyUI'
import './styles.css'
import './directory.css'
import './genz.css'
import './app-theme.css'      // light app theme + mobile shell
import './ui2.css'            // mobile-demo look for public + intern pages (keep this import last)

if ('serviceWorker' in navigator && import.meta.env.PROD) {          // installable app + offline page (see public/sw.js)
  window.addEventListener('load', () => { navigator.serviceWorker.register('/sw.js').catch(() => {}) })
}

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <App />
          <PushPrompt />
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>,
)