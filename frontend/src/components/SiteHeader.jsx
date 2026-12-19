import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { BookOpen, Menu, Moon, Search, Sun, X } from 'lucide-react'
import { useTheme } from '../hooks/useTheme'
import useAuth from '../hooks/useAuth'
import { dashboardPathForRole } from '../utils/roleNavigation'

const navItems = [
  { label: 'Home', to: '/' },
  { label: 'Courses', to: '/courses' },
  { label: 'Projects', to: '/projects' },
  { label: 'Internships', to: '/internships' },
  { label: 'Certificates', to: '/certificates' },
  { label: 'About Us', to: '/about' },
  { label: 'Contact Us', to: '/contact' },
]

const studentNavItems = [
  { label: 'Overview', to: '/dashboard' },
  { label: 'My courses', to: '/dashboard#enrolled-courses' },
  { label: 'My internship', to: '/my-internship' },
]

const mentorNavItems = [
  { label: 'Mentor dashboard', to: '/mentor/internships' },
]

const adminNavItems = [
  { label: 'Admin dashboard', to: '/admin-dashboard' },
]

export default function SiteHeader() {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const navigate = useNavigate()
  const { theme, toggleTheme } = useTheme()
  const { user, loading, logout } = useAuth()
  const isMentor = user?.role === 'MENTOR'
  const isAdmin = user?.role === 'ADMIN' || user?.role === 'CONTENT_MANAGER'
  const homePath = user ? dashboardPathForRole(user.role) : '/'
  const visibleNavItems = loading ? [] : user ? isMentor ? mentorNavItems : isAdmin ? adminNavItems : studentNavItems : navItems

  function search(event) {
    event.preventDefault()
    navigate(`/courses${query.trim() ? `?q=${encodeURIComponent(query.trim())}` : ''}`)
    setOpen(false)
  }

  async function handleLogout() {
    const destination = isMentor ? '/mentor-login' : isAdmin ? '/admin-login' : '/'
    try {
      await logout()
    } finally {
      navigate(destination, { replace: true })
    }
  }

  return (
    <header className={`site-header ${user ? 'student-site-header' : ''}`} id="top">
      <div className="header-inner">
        <Link className="brand-lockup" to={homePath} aria-label={user ? 'Account dashboard' : 'JoduSkills home'}>
          <img src="/brand-assets/logo.webp.png" alt="" className="brand-symbol" />
          <img src="/brand-assets/brand-name.webp.png" alt="JoduSkills — Online Internships for Future Innovators" className="brand-wordmark" />
        </Link>
        <nav className={`primary-nav ${open ? 'nav-open' : ''}`} aria-label={user ? isMentor ? 'Mentor navigation' : isAdmin ? 'Admin navigation' : 'Student navigation' : 'Main navigation'}>
          {visibleNavItems.map((item) => <Link key={item.to} to={item.to} onClick={() => setOpen(false)}>{item.label}</Link>)}
          {!loading && <div className="mobile-auth">{user ? <><span>{user.username || 'Student'}</span><button type="button" onClick={handleLogout}>Log out</button></> : <><Link to="/login">Log in</Link><Link to="/register">Create account</Link></>}</div>}
        </nav>
        <div className="header-actions">
          {!loading && !user && <form className="global-search" role="search" onSubmit={search}>
            <Search size={16} aria-hidden="true" /><input value={query} onChange={(event) => setQuery(event.target.value)} aria-label="Search courses" placeholder="Search courses" />
          </form>}
          <button type="button" className="icon-button theme-toggle" onClick={toggleTheme} aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}>
            {theme === 'light' ? <Moon size={18} /> : <Sun size={18} />}
          </button>
          {user ? <><span className="student-header-name">{user.username || 'Student'}</span><button type="button" className="button button-outline" onClick={handleLogout}>Log out</button></> : !loading && <><Link className="login-link" to="/login">Log in</Link><Link className="button button-primary header-register" to="/register">Register</Link></>}
        </div>
        {!loading && <button className="icon-button mobile-menu" type="button" aria-label={open ? 'Close navigation' : 'Open navigation'} onClick={() => setOpen((value) => !value)}>
          {open ? <X size={21} /> : <Menu size={21} />}
        </button>}
      </div>
      <div className="header-subline"><BookOpen size={13} />{user ? isMentor ? 'Your mentor workspace' : isAdmin ? 'Your administration workspace' : 'Your student learning space' : 'Practical learning, built for your next step'}</div>
    </header>
  )
}
