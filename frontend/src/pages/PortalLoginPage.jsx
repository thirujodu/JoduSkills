import { useEffect, useState } from 'react'
import { ArrowRight, Eye, EyeOff, LockKeyhole, LogOut, ShieldCheck } from 'lucide-react'
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import useAuth from '../hooks/useAuth'
import { dashboardPathForRole, safeDashboardDestination } from '../utils/roleNavigation'
import '../styles/portal-login.css'

const portalConfig = {
  admin: {
    roles: ['ADMIN', 'CONTENT_MANAGER'],
    title: 'Administrator Login',
    subtitle: 'Secure access to JoduSkills administration and course management.',
    eyebrow: 'AUTHORIZED PERSONNEL ONLY',
    iconLabel: 'Administration security',
  },
  mentor: {
    roles: ['MENTOR'],
    title: 'Mentor Login',
    subtitle: 'Sign in to review assigned students, submissions and evaluations.',
    eyebrow: 'MENTOR WORKSPACE',
    iconLabel: 'Mentor workspace security',
  },
}

function PasswordField({ value, onChange }) {
  const [visible, setVisible] = useState(false)
  return (
    <div className="portal-password-field">
      <input
        required
        type={visible ? 'text' : 'password'}
        autoComplete="current-password"
        minLength="8"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Enter your password"
      />
      <button type="button" aria-label={visible ? 'Hide password' : 'Show password'} onClick={() => setVisible((current) => !current)}>
        {visible ? <EyeOff size={18} /> : <Eye size={18} />}
      </button>
    </div>
  )
}

export default function PortalLoginPage({ portal, onRouteReadinessChange }) {
  const config = portalConfig[portal]
  const { user, loading, login, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [switching, setSwitching] = useState(false)
  const intended = searchParams.get('returnTo') || location.state?.from || ''

  useEffect(() => {
    onRouteReadinessChange?.(true)
  }, [onRouteReadinessChange])

  if (!loading && user && config.roles.includes(user.role)) {
    return <Navigate to={safeDashboardDestination(user.role, intended) || dashboardPathForRole(user.role)} replace />
  }

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const profile = await login({ username, password }, portal)
      navigate(safeDashboardDestination(profile.role, intended) || dashboardPathForRole(profile.role), { replace: true })
    } catch (requestError) {
      setError(requestError.data?.detail || requestError.message || 'Unable to sign in. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  async function switchAccount() {
    setSwitching(true)
    setError('')
    try {
      await logout()
    } catch {
      setError('Unable to end the existing session. Please retry.')
    } finally {
      setSwitching(false)
    }
  }

  return (
    <main className={`portal-login-page portal-login-${portal}`}>
      <div className="portal-login-orb portal-login-orb-one" />
      <div className="portal-login-orb portal-login-orb-two" />
      <div className="portal-login-shell">
        <section className="portal-login-brand" aria-label="JoduSkills">
          <img src="/brand-assets/logo.webp.png" alt="" />
          <div><strong>JoduSkills</strong><span>Online Internships for Future Innovators</span></div>
          <p>Secure role-based access for the people who keep JoduSkills moving.</p>
        </section>
        <section className="portal-login-card">
          <div className="portal-login-icon" aria-hidden="true"><ShieldCheck size={25} /></div>
          <span className="eyebrow">{config.eyebrow}</span>
          <h1>{config.title}</h1>
          <p>{config.subtitle}</p>
          {user && !config.roles.includes(user.role) ? (
            <div className="portal-account-switch" role="alert">
              <LockKeyhole size={20} />
              <div><strong>You are signed in as {user.username}</strong><p>This account does not have access to this portal. End the existing session before signing in with another account.</p></div>
              <button type="button" className="button button-primary" disabled={switching} onClick={switchAccount}><LogOut size={16} />{switching ? 'Signing out…' : 'Log out and switch account'}</button>
            </div>
          ) : (
            <form onSubmit={submit}>
              <label>Username<input required autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} placeholder="Enter your username" /></label>
              <label>Password<PasswordField value={password} onChange={setPassword} /></label>
              <div className="portal-login-links"><span><LockKeyhole size={14} /> Secure portal</span><Link to="/forgot-password">Forgot password?</Link></div>
              {error && <p className="portal-login-error" role="alert">{error}</p>}
              <button type="submit" className="button button-primary button-full" disabled={busy}>{busy ? 'Verifying credentials…' : 'Secure Login'} <ArrowRight size={16} /></button>
            </form>
          )}
          <p className="portal-login-note"><ShieldCheck size={14} /> Authentication is verified by Django and protected by role permissions.</p>
          <Link className="portal-login-public" to="/">Return to JoduSkills website</Link>
        </section>
      </div>
    </main>
  )
}
