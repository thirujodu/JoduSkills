import { useEffect, useState } from 'react'
import { BadgeCheck, ShieldCheck } from 'lucide-react'
import { useParams } from 'react-router-dom'
import { internshipService } from '../services/api'

function formatDate(value) {
  const date = /^\d{4}-\d{2}-\d{2}$/.test(value)
    ? new Date(`${value}T00:00:00`)
    : new Date(value)
  return date.toLocaleDateString()
}

export default function CertificateVerificationPage() {
  const { token } = useParams()
  const [verification, setVerification] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    internshipService.verifyCertificate(token)
      .then((data) => active && setVerification(data))
      .catch((requestError) => active && setError(requestError.message))
    return () => { active = false }
  }, [token])

  const heading = verification?.status === 'valid'
    ? 'Certificate verified'
    : verification?.status === 'revoked'
      ? 'Certificate revoked'
      : verification?.status === 'invalid'
        ? 'Certificate not found'
        : 'Verifying certificate'

  return (
    <div className="container page-wrap narrow-page">
      <section className="page-intro">
        <span className="eyebrow">JoduSkills · Certificate verification</span>
        <h1>{heading}</h1>
        <p>This public check confirms certificate status without exposing student contact or account information.</p>
      </section>
      <article className="policy-card" aria-live="polite">
        {verification?.status === 'valid' ? <BadgeCheck size={23} />
          : <ShieldCheck size={23} />}
        <div>
          {error ? <p className="internship-error" role="alert">{error}</p>
            : !verification ? <p>Checking the certificate record…</p>
              : verification.status === 'valid' ? <>
                <h2>Valid certificate</h2>
                <p><strong>Certificate number:</strong> {verification.certificate_number}</p>
                <p><strong>Program:</strong> {verification.program_name}</p>
                <p><strong>Duration:</strong> {verification.duration_days} days</p>
                <p><strong>Completed:</strong> {formatDate(verification.completion_date)}</p>
                <p><strong>Issued:</strong> {formatDate(verification.issued_at)}</p>
              </> : verification.status === 'revoked' ? <>
                <h2>Revoked certificate</h2>
                <p><strong>Certificate number:</strong> {verification.certificate_number}</p>
                <p>It is no longer valid.</p>
              </> : <h2>No matching JoduSkills certificate was found.</h2>}
        </div>
      </article>
    </div>
  )
}
