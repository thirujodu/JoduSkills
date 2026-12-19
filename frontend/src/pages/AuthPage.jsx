import { useState } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { ArrowLeft, ArrowRight, Eye, EyeOff, KeyRound, LockKeyhole, Mail, ShieldCheck, UserRound } from 'lucide-react'
import useAuth from '../hooks/useAuth'
import { authService } from '../services/api'
import { dashboardPathForRole } from '../utils/roleNavigation'

const publicRegistrationEnabled = import.meta.env.VITE_ENABLE_PUBLIC_REGISTRATION === 'true'
  || (import.meta.env.DEV && import.meta.env.VITE_ENABLE_PUBLIC_REGISTRATION !== 'false')

function safeReturnTo(value) {
  return typeof value === 'string' && value.startsWith('/') && !value.startsWith('//') ? value : ''
}

const headings = {
  login: ['Welcome back', 'Sign in to pick up where you left off.'],
  register: ['Create your account', 'Start learning at your own pace.'],
  forgot: ['Forgot your password?', 'Enter your email and we’ll help you reset it.'],
  reset: ['Choose a new password', 'Create a strong password for your account.'],
}

function PasswordField({ label, value, onChange, autoComplete }) {
  const [visible, setVisible] = useState(false)
  return (
    <label>{label}<div className="password-input">
      <input required type={visible ? 'text' : 'password'} autoComplete={autoComplete} minLength="8" value={value} onChange={(event) => onChange(event.target.value)} placeholder="At least 8 characters" />
      <button type="button" aria-label={visible ? `Hide ${label.toLowerCase()}` : `Show ${label.toLowerCase()}`} onClick={() => setVisible((current) => !current)}>{visible ? <EyeOff size={17} /> : <Eye size={17} />}</button>
    </div></label>
  )
}

export default function AuthPage({ mode }) {
  const [successMessage, setSuccessMessage] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [passwordError, setPasswordError] = useState('')
  const [sent, setSent] = useState(false)
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [values, setValues] = useState({ fullName: '', email: '', mobile: '', qualification: '', year: '' })
  const [username, setUsername] = useState('')
  const [loading, setLoading] = useState(false)
  const { user, login, register, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const resetUid = searchParams.get('uid') || ''
  const resetToken = searchParams.get('token') || ''
  const returnTo = safeReturnTo(searchParams.get('returnTo') || location.state?.from)
  const isRegister = mode === 'register'
  const isForgot = mode === 'forgot'
  const isReset = mode === 'reset'
  const registrationDisabled = isRegister && !publicRegistrationEnabled
  const [title, subtitle] = registrationDisabled
    ? ['Registration is coming soon', 'We are confirming privacy and launch details before opening public accounts.']
    : headings[mode] || headings.login
  const [switching, setSwitching] = useState(false)

  async function switchAccount() {
    setSwitching(true)
    try {
      await logout()
    } finally {
      setSwitching(false)
    }
  }

  if (mode === 'login' && user && user.role !== 'STUDENT') {
    return (
      <div className="auth-page container">
        <div className="auth-form-side auth-form-side-only"><div className="auth-form-wrap">
          <span className="eyebrow">ACCOUNT SWITCH REQUIRED</span>
          <h1>Use the correct login portal</h1>
          <p className="auth-subtitle">You are currently signed in as {user.username}. Log out before using the student login.</p>
          <button type="button" className="button button-primary button-full" disabled={switching} onClick={switchAccount}>{switching ? 'Signing out…' : 'Log out and switch account'} <ArrowRight size={16} /></button>
          <Link className="auth-switch-link" to={dashboardPathForRole(user.role)}>Return to your dashboard <ArrowRight size={14} /></Link>
        </div></div>
      </div>
    )
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setSuccessMessage('')
    setErrorMessage('')
    setPasswordError('')
    if ((isRegister || isReset) && password !== confirm) {
      setPasswordError('Your passwords do not match. Please check and try again.')
      return
    }
    setLoading(true)
    try {
      if (isForgot) {
        const result = await authService.requestPasswordReset(values.email)
        setSuccessMessage(result.detail)
        setSent(true)
      } else if (isReset) {
        const result = await authService.confirmPasswordReset({
          uid: resetUid,
          token: resetToken,
          new_password: password,
          confirm_password: confirm,
        })
        setSuccessMessage(result.detail)
        setSent(true)
      } else if (isRegister) {
        const parts = values.fullName.trim().split(/\s+/)
        const profile = await register({
          username: username.trim(),
          first_name: parts.shift() || '',
          last_name: parts.join(' ') || '',
          email: values.email,
          password,
          confirm_password: confirm,
          phone_number: values.mobile,
          qualification: values.qualification,
          graduation_year: values.year ? Number(values.year) : null,
        })
        navigate(returnTo || dashboardPathForRole(profile.role), { replace: true })
      } else {
        const profile = await login({ username: username || values.email, password })
        navigate(returnTo || dashboardPathForRole(profile.role), { replace: true })
      }
    } catch (requestError) {
      const data = requestError.data
      const firstDetail = data && typeof data === 'object'
        ? Object.values(data)
          .flatMap((value) => Array.isArray(value) ? value : [value])
          .find((value) => typeof value === 'string' && value.trim())
        : null
      setErrorMessage(firstDetail || requestError.message || 'Something went wrong. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page container">
      <div className="auth-art">
        <div className="auth-art-glow" />
        <Link to="/" className="auth-brand"><img src="/brand-assets/logo.webp.png" alt="" /><span>JoduSkills<small>Online Internships for Future Innovators</small></span></Link>
        <div className="auth-art-message"><span className="eyebrow">LEARN FROM WHERE YOU ARE</span><h2>Make room for<br /><em>what’s next.</em></h2><p>Build skills through clear lessons, useful practice, and projects that are yours.</p><div className="auth-art-decoration"><div><KeyRound size={20} /></div><div><LockKeyhole size={17} /></div><div><UserRound size={17} /></div></div></div>
        <div className="auth-art-footer"><ShieldCheck size={15} /> A learning space for curious minds</div>
      </div>
      <div className="auth-form-side"><div className="auth-form-wrap">
        <Link className="auth-back" to={mode === 'login' ? '/' : '/login'}><ArrowLeft size={15} /> {mode === 'login' ? 'Back to home' : 'Back to sign in'}</Link>
        <span className="eyebrow">{isRegister ? 'JOIN JODUSKILLS' : isForgot || isReset ? 'ACCOUNT RECOVERY' : 'YOUR LEARNER SPACE'}</span>
        <h1>{title}</h1><p className="auth-subtitle">{subtitle}</p>
        {registrationDisabled ? <div className="auth-success" role="status"><div><ShieldCheck size={22} /></div><h2>Public registration is not available yet</h2><p>We’ll open new accounts after the remaining privacy and launch requirements are confirmed.</p><Link className="button button-outline button-full" to="/login">Sign in to an existing account <ArrowRight size={15} /></Link></div>
          : sent ? <div className="auth-success" role="status"><div><Mail size={22} /></div><h2>{isForgot ? 'Request received' : 'Password updated'}</h2><p>{successMessage}</p><Link className="button button-outline button-full" to="/login">Return to sign in <ArrowRight size={15} /></Link></div>
            : isReset && (!resetUid || !resetToken) ? <div className="auth-success" role="alert"><div><ShieldCheck size={22} /></div><h2>Reset link is incomplete</h2><p>Request a new password reset link to continue.</p><Link className="button button-outline button-full" to="/forgot-password">Request a new link <ArrowRight size={15} /></Link></div>
              : <form className="auth-form" onSubmit={handleSubmit}>
          {isRegister && <>
            <label>Username<input required autoComplete="username" name="username" value={username} onChange={(event) => setUsername(event.target.value)} placeholder="Choose a username" /></label>
            <label>Full name<input required autoComplete="name" name="fullName" value={values.fullName} onChange={(event) => setValues({ ...values, fullName: event.target.value })} placeholder="e.g. Alex Learner" /></label>
            <label>Email address<input required type="email" autoComplete="email" name="email" value={values.email} onChange={(event) => setValues({ ...values, email: event.target.value })} placeholder="you@example.com" /></label>
            <div className="form-row"><label>Mobile number<input required type="tel" inputMode="tel" pattern="\+?[0-9]{8,15}" autoComplete="tel" name="mobile" value={values.mobile} onChange={(event) => setValues({ ...values, mobile: event.target.value })} placeholder="+919876543210" /></label><label>Qualification<select required value={values.qualification} onChange={(event) => setValues({ ...values, qualification: event.target.value })}><option value="">Select</option><option>Undergraduate</option><option>Graduate</option><option>Postgraduate</option><option>Diploma</option><option>Other</option></select></label></div>
            <label>Graduation year<input required type="number" inputMode="numeric" min="1990" max="2040" name="year" value={values.year} onChange={(event) => setValues({ ...values, year: event.target.value })} placeholder="e.g. 2026" /></label>
          </>}
          {mode === 'login' && <label>Username<input required autoComplete="username" name="username" value={username} onChange={(event) => setUsername(event.target.value)} placeholder="Your username" /></label>}
          {isForgot && <label>Email address<input required type="email" autoComplete="email" name="email" value={values.email} onChange={(event) => setValues({ ...values, email: event.target.value })} placeholder="you@example.com" /></label>}
          {(mode === 'login' || isRegister || isReset) && <PasswordField label="Password" value={password} onChange={setPassword} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />}
          {(isRegister || isReset) && <PasswordField label="Confirm password" value={confirm} onChange={setConfirm} autoComplete="new-password" />}
          {passwordError && <p className="field-error" role="alert">{passwordError}</p>}
          {mode === 'login' && <div className="auth-form-links"><label className="checkbox-label"><input type="checkbox" /> Remember me</label><Link to="/forgot-password">Forgot password?</Link></div>}
          {errorMessage && <p className="form-note" role="alert">{errorMessage}</p>}
          <button type="submit" className="button button-primary button-full" disabled={loading}>{loading ? 'Please wait…' : isRegister ? 'Create account' : isForgot ? 'Send reset instructions' : isReset ? 'Reset password' : 'Sign in'} <ArrowRight size={16} /></button>
          <p className="auth-privacy-note"><ShieldCheck size={14} /> Your password is sent securely to Django for verification.</p>
        </form>}
        {!sent && !isForgot && !isReset && publicRegistrationEnabled && <p className="auth-switch">{isRegister ? 'Already have an account?' : 'New to JoduSkills?'} <Link to={`${isRegister ? '/login' : '/register'}${returnTo ? `?returnTo=${encodeURIComponent(returnTo)}` : ''}`} state={location.state}>{isRegister ? 'Sign in' : 'Create an account'}</Link></p>}
        {isForgot && !sent && publicRegistrationEnabled && <Link className="auth-switch-link" to={`/register${returnTo ? `?returnTo=${encodeURIComponent(returnTo)}` : ''}`} state={location.state}>New to JoduSkills? Create an account <ArrowRight size={14} /></Link>}
      </div></div>
    </div>
  )
}
