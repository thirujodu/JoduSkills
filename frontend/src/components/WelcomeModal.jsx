import { useEffect, useRef, useState } from 'react'
import { ArrowRight, BookOpen, LogIn, UserPlus, X } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import useAuth from '../hooks/useAuth'

const PREFERENCE_KEY = 'joduskills-welcome-preference'
const publicRegistrationEnabled = import.meta.env.VITE_ENABLE_PUBLIC_REGISTRATION === 'true'
  || (import.meta.env.DEV && import.meta.env.VITE_ENABLE_PUBLIC_REGISTRATION !== 'false')

function readPreference() {
  try {
    return window.localStorage.getItem(PREFERENCE_KEY)
  } catch {
    return null
  }
}

function savePreference(value) {
  try {
    window.localStorage.setItem(PREFERENCE_KEY, value)
  } catch {
    // The modal remains dismissible when browser storage is unavailable.
  }
}

export default function WelcomeModal() {
  const { user, loading } = useAuth()
  const navigate = useNavigate()
  const [preference, setPreference] = useState(readPreference)
  const closeButtonRef = useRef(null)
  const open = !loading && !user && !preference

  useEffect(() => {
    if (!open) return undefined
    closeButtonRef.current?.focus()
    return () => {
      document.body.style.removeProperty('overflow')
    }
  }, [open])

  function dismiss(preference = 'dismissed') {
    savePreference(preference)
    setPreference(preference)
  }

  function continueAsGuest() {
    dismiss('guest')
    navigate('/courses')
  }

  if (!open) return null

  return (
    <div className="welcome-modal-backdrop" role="presentation">
      <section className="welcome-modal" role="dialog" aria-modal="true" aria-labelledby="welcome-modal-title" aria-describedby="welcome-modal-description">
        <button ref={closeButtonRef} type="button" className="icon-button welcome-modal-close" aria-label="Dismiss welcome message" onClick={() => dismiss()}>
          <X size={19} />
        </button>
        <div className="welcome-modal-icon"><BookOpen size={27} /></div>
        <span className="eyebrow">WELCOME TO JODUSKILLS</span>
        <h2 id="welcome-modal-title">Learn something useful today.</h2>
        <p id="welcome-modal-description">Explore published lessons, examples, practice exercises, and assessments without an account. Sign in only when you want permanent progress or internship services.</p>
        <div className="welcome-modal-actions">
          <Link className="button button-outline" to="/login" onClick={() => dismiss('login')}><LogIn size={16} /> Login</Link>
          {publicRegistrationEnabled
            ? <Link className="button button-primary" to="/register" onClick={() => dismiss('register')}><UserPlus size={16} /> Create Free Account</Link>
            : <button type="button" className="button button-primary" disabled>Create Free Account</button>}
          <button type="button" className="button button-guest" onClick={continueAsGuest}>Continue Learning as Guest <ArrowRight size={16} /></button>
        </div>
        {publicRegistrationEnabled
          ? <button type="button" className="welcome-modal-dismiss" onClick={() => dismiss()}>Not now</button>
          : <p className="welcome-modal-note">Public account registration is currently unavailable.</p>}
      </section>
    </div>
  )
}
