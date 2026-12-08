import { Loading } from './components/ui'
import { useEffect, useRef, useState } from 'react'
import { Navigate, NavLink, Outlet, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { api } from './api'
import { useAuth, useSite } from './auth'
import { Brand } from './components/Brand'
import { ThemeToggle } from './components/Theme'
import { AppDock } from './components/Dock'
import { NavBadge, badgeFor, useNotify } from './components/NotifyUI'
import Home from './pages/public/Home'
import PathPage from './pages/public/PathPage'
import Help from './pages/public/Help'
import Apply from './pages/public/Apply'
import Login from './pages/public/Login'
import ChangePassword from './pages/public/ChangePassword'
import Dashboard from './pages/student/Dashboard'
import MyTasks from './pages/student/Tasks'
import ProjectRepo from './pages/student/ProjectRepo'
import CalendarPage from './pages/student/CalendarPage'
import ChatPage from './pages/student/ChatPage'
import Team from './pages/student/Team'
import Overview from './pages/staff/Overview'
import Applications from './pages/staff/Applications'
import Students from './pages/staff/Students'
import StudentDetail from './pages/staff/StudentDetail'
import TasksAdmin from './pages/staff/Tasks'
import Review from './pages/staff/Review'
import Groups from './pages/staff/Groups'
import Schedule from './pages/staff/Schedule'
import Announcements from './pages/staff/Announcements'
import Mentors from './pages/staff/Mentors'
import Settings from './pages/staff/Settings'
import TestPage from './pages/student/TestPage'
import TestManager from './pages/staff/TestManager'
import TestResults from './pages/staff/TestResults'
import InternAdmin from './pages/staff/InternAdmin'
import Interviews from './pages/staff/Interviews'
import Legal from './pages/public/Legal'
import { ForgotPassword, Register, ResetPassword, VerifyEmail } from './pages/public/Account'
import Status from './pages/public/Status'
import Me from './pages/public/Me'
import Reviews from './pages/public/Reviews'
import Resume from './pages/public/Resume'
import Jobs from './pages/public/Jobs'
import Courses from './pages/public/Courses'
import ClassRegister from './pages/public/ClassRegister'
import ClassDashboard from './pages/public/ClassDashboard'
import JobsAdmin from './pages/staff/JobsAdmin'
import CompletionForm from './pages/public/CompletionForm'
import Pay from './pages/public/Pay'
import { CertificatePage, VerifyCertificate } from './pages/public/Certificate'
import { AdReport, Advertise } from './pages/public/Advertise'
import Templates from './pages/staff/Templates'
import Slots from './pages/staff/Slots'
import Automation from './pages/staff/Automation'
import Money from './pages/staff/Money'
import LegalAdmin from './pages/staff/LegalAdmin'
import ClassApprovals from './pages/staff/ClassApprovals'

function Shell({ links }) {
  const { user, logout } = useAuth()
  const nav = useNavigate()
  const loc = useLocation()
  const homePath = user.role === 'student' ? '/app' : '/admin'
  const chatPath = user.role === 'student' ? '/app/chat' : '/admin/chat'
  const nc = useNotify()
  const [chatUnread, setChatUnread] = useState(0)
  const [chatPop, setChatPop] = useState(null)
  const prevMaxRef = useRef(0)

  useEffect(() => {
    if (!user?.id) return
    const key = `upstep_chat_seen_${user.id}`
    let dead = false
    const check = async () => {
      try {
        const stored = Number(localStorage.getItem(key) || 0)
        const d = await api(`/chat/unread?after=${stored}`)
        if (dead) return
        if (!stored && d.max_id) {
          localStorage.setItem(key, String(d.max_id))
          prevMaxRef.current = d.max_id
          setChatUnread(0)
          return
        }
        if (loc.pathname === chatPath) {
          if (d.max_id) localStorage.setItem(key, String(d.max_id))
          prevMaxRef.current = d.max_id || prevMaxRef.current
          setChatUnread(0)
          setChatPop(null)
          return
        }
        setChatUnread(d.unread || 0)
        if ((d.unread || 0) > 0 && d.latest && d.latest.id > prevMaxRef.current) {
          prevMaxRef.current = d.latest.id
          setChatPop(d.latest)
        }
      } catch { /* ignore transient poll errors */ }
    }
    check()
    const id = setInterval(check, 12000)
    return () => { dead = true; clearInterval(id) }
  }, [user?.id, loc.pathname, chatPath])

  const goBack = () => {
    if (window.history.length > 1 && loc.pathname !== homePath) nav(-1)
    else nav(loc.pathname !== homePath ? homePath : '/')
  }
  return (
    <div className="app">
      <aside className="side">
        <Brand />
        <nav aria-label="Main">
          {links.map((l) => (
            <NavLink key={l.to} to={l.to} end={l.end} className={({ isActive }) => `nl ${isActive ? 'active' : ''}`}>
              <span>{l.label}</span>
              <NavBadge n={l.to === chatPath ? chatUnread : badgeFor(l.to, nc)} />
            </NavLink>
          ))}
        </nav>
        <div className="who">
          <div><b>{user.name}</b><span>{user.role === 'student' ? 'Student' : user.role === 'mentor' ? 'Mentor' : 'Admin'}</span></div>
          <button onClick={logout}>Sign out</button>
        </div>
      </aside>
      <header className="m-top"><Brand /><div className="row" style={{ gap: 8 }}><ThemeToggle /><button className="btn ghost sm" onClick={logout}>Sign out</button></div></header>
      <main className="main">
        <div className="ux-back-row">
          <button type="button" className="btn ghost sm" onClick={goBack} aria-label="Go back">← Back</button>
          <ThemeToggle showLabel />
        </div>
        <Outlet />
      </main>
      {chatPop && loc.pathname !== chatPath && (
        <div className="ux-wa-pop" role="status">
          <button type="button" className="ux-wa-pop-body" onClick={() => { setChatPop(null); nav(chatPath) }}>
            <span className="ux-wa-badge">{chatUnread || 1}</span>
            <div>
              <b>{chatPop.sender_name || 'New message'}</b>
              <span>{chatPop.body}</span>
            </div>
          </button>
          <button type="button" className="ux-wa-pop-x" aria-label="Dismiss" onClick={() => setChatPop(null)}>×</button>
        </div>
      )}
      <AppDock links={links} student={user.role === 'student'} chatUnread={chatUnread} />
    </div>
  )
}

const STUDENT_LINKS = [
  { to: '/app', label: 'Home', end: true }, { to: '/app/tasks', label: 'My tasks' },
  { to: '/app/project', label: 'Project & GitHub' },
  { to: '/app/test', label: 'Test' },
  { to: '/app/chat', label: 'Chat' },
]
const STAFF_LINKS = (role) => [
  { to: '/admin', label: 'Overview', end: true },
  ...(role === 'admin' ? [{ to: '/admin/applications', label: 'Applications' }] : []),
  { to: '/admin/students', label: 'Students' }, { to: '/admin/tasks', label: 'Tasks' },
  ...(role === 'mentor' ? [{ to: '/admin/review', label: 'Review work' }] : []),
  ...(role === 'admin' ? [{ to: '/admin/groups', label: 'Groups' }] : []),
  { to: '/admin/schedule', label: 'Schedule' },
  { to: '/admin/chat', label: 'Chat' },
  ...(role === 'mentor' ? [{ to: '/admin/slots', label: 'Interview slots' }] : []),
  ...(role === 'admin' ? [
    { to: '/admin/jobs', label: 'Remote Jobs' },
    { to: '/admin/class-approvals', label: 'Class approvals' },
    { to: '/admin/tests', label: 'Tests' }, { to: '/admin/test-results', label: 'Test Results' }, { to: '/admin/intern-programme', label: 'Intern programme' },
    { to: '/admin/interviews', label: 'Interviews' },
    { to: '/admin/slots', label: 'Interview slots' },
    { to: '/admin/templates', label: 'Task templates' },
    { to: '/admin/money', label: 'Money & certificates' }, { to: '/admin/automation', label: 'Automation' }, { to: '/admin/legal', label: 'Legal pages' },
    { to: '/admin/announcements', label: 'Announcements' }, { to: '/admin/mentors', label: 'Mentors' }, { to: '/admin/settings', label: 'Settings' },
  ] : []),
]

function Guard({ area }) {
  const { user, ready } = useAuth()
  const loc = useLocation()
  if (!ready) return <Loading />
  if (!user) return <Navigate to="/login" replace state={{ from: loc.pathname }} />
  if (user.must_change_password) return <Navigate to="/change-password" replace />
  if (user.role === 'member') return <Navigate to="/" replace />
  if (user.role === 'applicant') return <Navigate to="/me" replace />         // applicants have their own dashboard
  const isStudent = user.role === 'student'
  if ((area === 'student') !== isStudent) return <Navigate to={isStudent ? '/app' : '/admin'} replace />
  return <Shell links={isStudent ? STUDENT_LINKS : STAFF_LINKS(user.role)} />
}

function MeGuard() {
  const { user, ready } = useAuth()
  if (!ready) return <Loading />
  if (!user) return <Navigate to="/login" replace state={{ from: '/me' }} />
  if (user.role !== 'applicant') return <Navigate to={user.role === 'student' ? '/app' : user.role === 'member' ? '/' : '/admin'} replace />
  return <Me />
}

function NotFound() {
  const site = useSite()
  return (
    <div className="auth-box"><Brand /><h1 style={{ fontSize: '2rem', margin: '28px 0 8px' }}>Page not found</h1>
      <p className="muted">The page you opened does not exist at {site.company_name}.</p><NavLink className="btn" to="/">Go to the home page</NavLink></div>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/path" element={<PathPage />} />
      <Route path="/reviews" element={<Reviews />} />
      <Route path="/jobs" element={<Jobs />} />
      <Route path="/jobs/resume" element={<Resume />} />
      <Route path="/resume" element={<Navigate to="/jobs/resume" replace />} />
      <Route path="/courses" element={<Courses />} />
      <Route path="/courses/register" element={<ClassRegister />} />
      <Route path="/courses/dashboard" element={<ClassDashboard />} />
      <Route path="/help" element={<Help />} />
      <Route path="/apply" element={<Apply />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password/:token" element={<ResetPassword />} />
      <Route path="/verify-email/:token" element={<VerifyEmail />} />
      <Route path="/classes/*" element={<Navigate to="/" replace />} />
      <Route path="/list-your-class" element={<Navigate to="/" replace />} />
      <Route path="/advertise" element={<Advertise />} />
      <Route path="/ad-report/:token" element={<AdReport />} />
      <Route path="/terms" element={<Legal slug="terms" />} />
      <Route path="/privacy" element={<Legal slug="privacy" />} />
      <Route path="/refund" element={<Legal slug="refund" />} />
      <Route path="/internship-terms" element={<Legal slug="internship-terms" />} />
      <Route path="/status/:token" element={<Status />} />
      <Route path="/completion-form/:token" element={<CompletionForm />} />
      <Route path="/me" element={<MeGuard />} />
      <Route path="/pay/:token" element={<Pay />} />
      <Route path="/verify/:no" element={<VerifyCertificate />} />
      <Route path="/certificate/:no" element={<CertificatePage />} />
      <Route path="/change-password" element={<ChangePassword />} />
      <Route path="/app" element={<Guard area="student" />}>
        <Route index element={<Dashboard />} />
        <Route path="tasks" element={<MyTasks />} />
        <Route path="project" element={<ProjectRepo />} />
        <Route path="calendar" element={<CalendarPage />} />
        <Route path="chat" element={<ChatPage />} />
        <Route path="team" element={<Team />} />
        <Route path="test" element={<TestPage />} />
      </Route>
      <Route path="/admin" element={<Guard area="staff" />}>
        <Route index element={<Overview />} />
        <Route path="applications" element={<Applications />} />
        <Route path="students" element={<Students />} />
        <Route path="students/:id" element={<StudentDetail />} />
        <Route path="tasks" element={<TasksAdmin />} />
        <Route path="review" element={<Review />} />
        <Route path="groups" element={<Groups />} />
        <Route path="schedule" element={<Schedule />} />
        <Route path="jobs" element={<JobsAdmin />} />
        <Route path="chat" element={<ChatPage />} />
        <Route path="announcements" element={<Announcements />} />
        <Route path="mentors" element={<Mentors />} />
        <Route path="settings" element={<Settings />} />
        <Route path="tests" element={<TestManager />} />
        <Route path="test-results" element={<TestResults />} />
        <Route path="intern-programme" element={<InternAdmin />} />
        <Route path="interviews" element={<Interviews />} />
        <Route path="slots" element={<Slots />} />
        <Route path="templates" element={<Templates />} />
        <Route path="money" element={<Money />} />
        <Route path="automation" element={<Automation />} />
        <Route path="legal" element={<LegalAdmin />} />
        <Route path="class-approvals" element={<ClassApprovals />} />
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  )
}