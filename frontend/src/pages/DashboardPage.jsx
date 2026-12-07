import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { ArrowRight, Bell, BookMarked, BookOpen, ChevronRight, ClipboardCheck, LayoutDashboard, LogOut, Menu, Settings, X } from 'lucide-react'
import { learningService } from '../services/api'
import useAuth from '../hooks/useAuth'

export default function DashboardPage() {
  const [menuOpen, setMenuOpen] = useState(false)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const { user, logout } = useAuth()
  const location = useLocation()

  useEffect(() => {
    let active = true
    learningService.dashboard()
      .then((dashboard) => active && setData(dashboard))
      .catch((requestError) => active && setError(requestError.message))
    return () => { active = false }
  }, [])

  useEffect(() => {
    if (data && location.hash === '#enrolled-courses') {
      document.getElementById('enrolled-courses')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }, [data, location.hash])

  const name = data?.profile
    ? [data.profile.first_name, data.profile.last_name].filter(Boolean).join(' ') || data.profile.username
    : user?.username || 'Learner'

  return (
    <div className="dashboard-wrap">
      <aside className={`dashboard-sidebar ${menuOpen ? 'dashboard-sidebar-open' : ''}`}>
        <div className="dashboard-brand-row">
          <Link to="/dashboard" className="dashboard-brand"><img src="/brand-assets/logo.webp.png" alt="" /><span>JoduSkills<small>LEARNER SPACE</small></span></Link>
          <button className="icon-button dashboard-close" onClick={() => setMenuOpen(false)} aria-label="Close dashboard menu"><X size={18} /></button>
        </div>
        <div className="dashboard-demo"><span className="demo-avatar">{name.charAt(0).toUpperCase()}</span><span><strong>{name}</strong><small>Student account</small></span></div>
        <nav aria-label="Student dashboard">
          <Link className="dashboard-nav-item selected" to="/dashboard"><LayoutDashboard size={17} />Overview</Link>
          <Link className="dashboard-nav-item" to="/dashboard#enrolled-courses"><BookOpen size={17} />My courses</Link>
          <Link className="dashboard-nav-item" to="/dashboard"><BookMarked size={17} />Saved tutorials</Link>
          <Link className="dashboard-nav-item" to="/dashboard"><ClipboardCheck size={17} />Quizzes & practice</Link>
          <Link className="dashboard-nav-item" to="/dashboard"><Settings size={17} />Account settings</Link>
        </nav>
        <button type="button" className="dashboard-logout" onClick={logout}><LogOut size={17} /> Log out</button>
      </aside>
      {menuOpen && <button className="sidebar-scrim dashboard-scrim" aria-label="Close dashboard menu" onClick={() => setMenuOpen(false)} />}
      <div className="dashboard-main">
        <div className="dashboard-header">
          <button className="icon-button dashboard-menu-trigger" onClick={() => setMenuOpen(true)} aria-label="Open dashboard menu"><Menu size={19} /></button>
          <span>Student workspace <ChevronRight size={14} /> <b>Overview</b></span>
          <button className="icon-button notification-button" aria-label="Notifications"><Bell size={18} /></button>
        </div>
        <div className="dashboard-content">
          <div className="dashboard-welcome">
            <div><span className="eyebrow">STUDENT DASHBOARD</span><h1>Welcome back, {name}</h1><p>Pick up where you left off.</p></div>
          </div>
          {error ? <section className="dashboard-panel"><h2>Dashboard unavailable</h2><p>{error}</p><button className="button button-outline" onClick={() => window.location.reload()}>Retry</button></section> : !data ? <div className="route-loading" role="status">Loading dashboard…</div> : <>
            <div className="dashboard-stats">
              <article><span>Enrolled courses</span><strong>{data.enrolled_courses?.length || 0}</strong><small><BookOpen size={14} /> Active learning</small></article>
              <article><span>Completed topics</span><strong>{data.completed_topic_count || 0}</strong><small><ClipboardCheck size={14} /> Verified progress</small></article>
              <article><span>Saved topics</span><strong>{data.saved_bookmarks?.length || 0}</strong><small><BookMarked size={14} /> Saved for later</small></article>
            </div>
            <div className="dashboard-columns">
              <section className="dashboard-panel continue-panel" id="enrolled-courses">
                <div className="panel-title"><div><span className="eyebrow">ENROLLED COURSES</span><h2>Continue learning</h2></div></div>
                {data.enrolled_courses?.length ? data.enrolled_courses.map((course) => (
                  <div className="continue-course" key={course.course_slug}>
                    <div className="continue-icon python-icon">JS</div>
                    <div className="continue-info"><span>{course.title.toUpperCase()}</span><h3>{course.status}</h3></div>
                    <Link to={`/courses/${course.course_slug}`} className="continue-button" aria-label={`Continue ${course.title}`}><ArrowRight size={18} /></Link>
                  </div>
                )) : <p>You are not enrolled in a course yet.</p>}
              </section>
              <section className="dashboard-panel activity-panel">
                <div className="panel-title"><div><span className="eyebrow">RECENT RESULTS</span><h2>Assessment attempts</h2></div></div>
                {data.recent_assessment_attempts?.length ? data.recent_assessment_attempts.map((attempt) => (
                  <div className="activity-row" key={attempt.id}><span className="activity-icon blue-bg"><ClipboardCheck size={17} /></span><div><strong>{attempt.assessment}</strong><small>{attempt.status} · {attempt.percentage}%</small></div></div>
                )) : <p>No assessment attempts yet.</p>}
              </section>
            </div>
          </>}
        </div>
      </div>
    </div>
  )
}
