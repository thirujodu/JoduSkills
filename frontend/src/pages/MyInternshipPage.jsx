import { useCallback, useEffect, useRef, useState } from 'react'
import { ArrowRight, BadgeCheck, ClipboardCheck, Clock3, FileText, FolderGit2, ShieldCheck } from 'lucide-react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { internshipService } from '../services/api'
import useAuth from '../hooks/useAuth'
import { dashboardPathForRole } from '../utils/roleNavigation'
import './InternshipsPage.css'

let razorpayScriptPromise

function loadRazorpayCheckout() {
  if (window.Razorpay) return Promise.resolve()
  if (!razorpayScriptPromise) {
    razorpayScriptPromise = new Promise((resolve, reject) => {
      const script = document.createElement('script')
      script.src = 'https://checkout.razorpay.com/v1/checkout.js'
      script.async = true
      script.onload = () => resolve()
      script.onerror = () => {
        razorpayScriptPromise = null
        reject(new Error('Razorpay checkout could not be loaded. Please try again.'))
      }
      document.body.appendChild(script)
    })
  }
  return razorpayScriptPromise
}

function SubmissionForm({ label, linkLabel = 'Submission link', onSubmit, disabled }) {
  const [responseText, setResponseText] = useState('')
  const [submissionUrl, setSubmissionUrl] = useState('')
  const [attachment, setAttachment] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const formRef = useRef(null)

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setSuccess('')
    const formData = new FormData()
    if (responseText.trim()) formData.append('response_text', responseText)
    if (submissionUrl.trim()) formData.append('submission_url', submissionUrl)
    if (attachment) formData.append('attachment', attachment)
    try {
      await onSubmit(formData)
      setResponseText('')
      setSubmissionUrl('')
      setAttachment(null)
      formRef.current?.reset()
      setSuccess('Your submission was recorded.')
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form ref={formRef} className="internship-submission-form" onSubmit={submit}>
      <label>{label} work<textarea value={responseText} onChange={(event) => setResponseText(event.target.value)} rows="4" maxLength="20000" placeholder="Describe or include your work…" /></label>
      <label>{linkLabel}<input type="url" value={submissionUrl} onChange={(event) => setSubmissionUrl(event.target.value)} placeholder="https://…" /></label>
      <label>Attach a file <small>PDF, DOC/DOCX, TXT, ZIP, PY, JS, HTML, or CSS · max 10 MB</small><input type="file" accept=".pdf,.doc,.docx,.txt,.zip,.py,.js,.html,.css" onChange={(event) => setAttachment(event.target.files?.[0] || null)} /></label>
      {error && <p className="internship-error" role="alert">{error}</p>}
      {success && <p className="internship-success" role="status">{success}</p>}
      <button className="button button-primary" type="submit" disabled={disabled || busy}>{busy ? 'Submitting…' : 'Submit for mentor review'} <ArrowRight size={15} /></button>
    </form>
  )
}

function SubmissionHistory({ items, kind }) {
  const [downloadError, setDownloadError] = useState('')
  if (!items.length) return null
  async function download(id) {
    setDownloadError('')
    try {
      const result = await internshipService.downloadSubmission(kind, id)
      const url = URL.createObjectURL(result.blob)
      const link = document.createElement('a')
      link.href = url
      link.download = result.filename || 'internship-submission'
      link.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (requestError) {
      setDownloadError(requestError.message)
    }
  }
  return (
    <div className="internship-history">
      <h4>Submission history</h4>
      {downloadError && <p className="internship-error" role="alert">{downloadError}</p>}
      {items.map((item) => <article key={item.id}>
        <div><strong>Attempt {item.attempt_number}</strong><span className={`internship-status status-${item.status.toLowerCase()}`}>{item.status.replaceAll('_', ' ')}</span></div>
        {item.response_text && <p>{item.response_text}</p>}
        {item.submission_url && <a href={item.submission_url} target="_blank" rel="noreferrer">Open submitted link</a>}
        {item.attachment_name && <button className="internship-file-link" type="button" onClick={() => download(item.id)}>{item.attachment_name.split('/').pop()} · Download</button>}
        {item.evaluations?.map((evaluation) => <blockquote key={evaluation.id}><strong>{evaluation.score} marks · {evaluation.decision.replaceAll('_', ' ')}</strong><p>{evaluation.feedback}</p><small>Feedback from {evaluation.mentor_name}</small></blockquote>)}
      </article>)}
    </div>
  )
}

function PaymentHistory({ payments }) {
  return (
    <section className="internship-dashboard-section">
      <div className="internship-section-heading"><div><span className="eyebrow">PAYMENT HISTORY</span><h2>Transactions</h2></div></div>
      {payments?.length ? <div className="internship-history">
        {payments.map((payment) => <article key={payment.id}>
          <div><strong>{payment.currency} {payment.amount} · {payment.provider}</strong><span className={`internship-status status-${payment.status.toLowerCase()}`}>{payment.status.replaceAll('_', ' ')}</span></div>
          <small>{new Date(payment.created_at).toLocaleString()}</small>
          {payment.provider_payment_id && <small>Reference: {payment.provider_payment_id}</small>}
        </article>)}
      </div> : <p className="internship-muted">No payment attempts have been recorded.</p>}
    </section>
  )
}

function PendingPayment({ enrollment, busy, error, onCheckout }) {
  return (
    <section className="internship-payment-pending">
      <div className="internship-pending-icon"><Clock3 size={22} /></div>
      <div><span className="eyebrow">PAYMENT PENDING</span><h2>Your internship is not active yet</h2>
        <p>{enrollment.payment_checkout_enabled
          ? 'This checkout is restricted to Razorpay test mode. No live payment will be accepted.'
          : 'Payment processing is currently disabled. Do not send money or share payment details. Your enrollment remains inactive until verified payment is enabled.'}</p>
        <dl><div><dt>Plan</dt><dd>{enrollment.plan_name}</dd></div><div><dt>Price snapshot</dt><dd>{enrollment.snapshot_currency} {enrollment.snapshot_price}</dd></div><div><dt>Duration snapshot</dt><dd>{enrollment.snapshot_duration_days} days</dd></div><div><dt>Payment status</dt><dd>{enrollment.payment_status || 'PENDING'}</dd></div></dl>
        {error && <p className="internship-error" role="alert">{error}</p>}
        {enrollment.payment_checkout_enabled && <button className="button button-primary" type="button" disabled={busy} onClick={onCheckout}>{busy ? 'Preparing secure checkout…' : 'Continue to test checkout'} <ArrowRight size={16} /></button>}
      </div>
    </section>
  )
}

export default function MyInternshipPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const [enrollments, setEnrollments] = useState([])
  const [enrollment, setEnrollment] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [paymentBusy, setPaymentBusy] = useState(false)
  const [paymentError, setPaymentError] = useState('')
  const [certificateError, setCertificateError] = useState('')
  const enrollmentId = searchParams.get('enrollment')

  const loadData = useCallback(async () => {
    const items = await internshipService.enrollments()
    const selected = items.find((item) => String(item.id) === enrollmentId) || items[0]
    const detail = selected ? await internshipService.enrollment(selected.id) : null
    setEnrollments(items)
    setEnrollment(detail)
  }, [enrollmentId])

  useEffect(() => {
    let active = true
    internshipService.enrollments()
      .then(async (items) => {
        const selected = items.find((item) => String(item.id) === enrollmentId) || items[0]
        const detail = selected ? await internshipService.enrollment(selected.id) : null
        if (!active) return
        setEnrollments(items)
        setEnrollment(detail)
      })
      .catch((requestError) => active && setError(requestError.message))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [enrollmentId])

  async function startCheckout() {
    if (!enrollment?.payment_checkout_enabled) return
    setPaymentBusy(true)
    setPaymentError('')
    try {
      const order = await internshipService.createPaymentOrder(enrollment.id)
      await loadRazorpayCheckout()
      const checkout = new window.Razorpay({
        key: order.key_id,
        amount: order.amount,
        currency: order.currency,
        name: 'JoduSkills',
        description: `${enrollment.plan_name} internship · test mode`,
        order_id: order.order_id,
        handler: async (result) => {
          setPaymentBusy(true)
          try {
            await internshipService.verifyPayment({
              payment_id: order.payment_id,
              razorpay_order_id: result.razorpay_order_id,
              razorpay_payment_id: result.razorpay_payment_id,
              razorpay_signature: result.razorpay_signature,
            })
            await loadData()
          } catch (requestError) {
            setPaymentError(requestError.message)
          } finally {
            setPaymentBusy(false)
          }
        },
        modal: {
          ondismiss: async () => {
            try {
              await internshipService.cancelPayment(order.payment_id)
              await loadData()
            } catch (requestError) {
              setPaymentError(requestError.message)
            }
          },
        },
      })
      checkout.on('payment.failed', async (event) => {
        const paymentId = event.error?.metadata?.payment_id
        if (!paymentId) {
          setPaymentError(event.error?.description || 'Razorpay could not complete this test payment.')
          return
        }
        try {
          const result = await internshipService.failPayment({
            payment_id: order.payment_id,
            razorpay_payment_id: paymentId,
          })
          setPaymentError(event.error?.description || 'The test payment failed.')
          await loadData()
          return result
        } catch (requestError) {
          setPaymentError(requestError.message)
        }
      })
      checkout.open()
    } catch (requestError) {
      setPaymentError(requestError.message)
    } finally {
      setPaymentBusy(false)
    }
  }

  async function downloadCertificate(id) {
    setCertificateError('')
    try {
      const result = await internshipService.downloadCertificate(id)
      const url = URL.createObjectURL(result.blob)
      const link = document.createElement('a')
      link.href = url
      link.download = result.filename || 'joduskills-certificate.pdf'
      link.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (requestError) {
      setCertificateError(requestError.message)
    }
  }

  if (user?.role !== 'STUDENT') return <Navigate to={dashboardPathForRole(user?.role)} replace />
  if (error) return <div className="container page-wrap internships-page"><div className="internship-error" role="alert">{error}</div><Link className="button button-outline" to="/internships">Browse internships</Link></div>

  return (
    <div className="container page-wrap internships-page">
      <header className="internship-hero internship-dashboard-hero">
        <span className="eyebrow">STUDENT INTERNSHIP DASHBOARD</span>
        <h1>My internship</h1>
        <p>Review your enrollment, weekly work, submissions, and mentor feedback.</p>
      </header>
      {enrollments.length > 1 && <label className="internship-enrollment-picker">Choose enrollment
        <select value={enrollment?.id || ''} onChange={(event) => { setLoading(true); navigate(`/my-internship?enrollment=${event.target.value}`) }}>
          {enrollments.map((item) => <option key={item.id} value={item.id}>{item.program_title} · {item.plan_name} · {item.status}</option>)}
        </select>
      </label>}
      {loading ? <div className="internship-empty" role="status">Loading your internship…</div>
        : !enrollment ? <section className="internship-empty"><FolderGit2 size={26} /><h2>No internship enrollment yet</h2><p>Choose an available program and plan to start the enrollment process.</p><Link className="button button-primary" to="/internships">Browse internships <ArrowRight size={16} /></Link></section>
        : enrollment.status === 'PAYMENT_PENDING' ? <><PendingPayment enrollment={enrollment} busy={paymentBusy} error={paymentError} onCheckout={startCheckout} /><PaymentHistory payments={enrollment.payments} /></>
          : <div className="internship-student-workspace">
            {paymentError && <p className="internship-error" role="alert">{paymentError}</p>}
            <section className="internship-overview-card">
              <div><span className="eyebrow">{enrollment.program_title}</span><h2>{enrollment.plan_name}</h2><p>{enrollment.plan_description}</p></div>
              <span className={`internship-status status-${enrollment.status.toLowerCase()}`}>{enrollment.status.replaceAll('_', ' ')}</span>
              <div className="internship-progress"><div><strong>Internship progress</strong><span>{enrollment.progress?.completed_items || 0} / {enrollment.progress?.total_items || 0} required items approved</span></div><progress max="100" value={enrollment.progress?.percentage || 0} /><b>{enrollment.progress?.percentage || 0}%</b></div>
              <div className="internship-date-row"><span>Starts {enrollment.starts_at ? new Date(enrollment.starts_at).toLocaleDateString() : '—'}</span><span>Ends {enrollment.ends_at ? new Date(enrollment.ends_at).toLocaleDateString() : '—'}</span><span>Mentor {enrollment.mentor || 'Not assigned yet'}</span></div>
            </section>

            <PaymentHistory payments={enrollment.payments} />

            {!['ACTIVE', 'COMPLETED'].includes(enrollment.status) && <div className="internship-note"><ShieldCheck size={17} />This enrollment is not active. Course access and submissions require verified payment and server activation.</div>}

            {['ACTIVE', 'COMPLETED'].includes(enrollment.status) && <>
              <section className="internship-dashboard-section">
                <div className="internship-section-heading"><div><span className="eyebrow">WEEKLY CURRICULUM</span><h2>Learn and deliver</h2></div></div>
                {enrollment.modules?.map((module) => <article className="internship-week-card" key={module.id}>
                  <span className="internship-week-number">WEEK {module.week_number}</span><div><h3>{module.title}</h3><p>{module.lesson_content}</p><strong>Objectives</strong><p>{module.learning_objectives}</p>
                    {module.assignments?.map((assignment) => {
                      const submissions = enrollment.assignment_submissions.filter((item) => item.assignment_id === assignment.id)
                      const latest = submissions[submissions.length - 1]
                      const canSubmit = enrollment.status === 'ACTIVE' && (!latest || latest.status === 'RESUBMISSION_REQUIRED')
                      return <article className="internship-work-card" key={assignment.id}>
                        <div className="internship-work-heading"><ClipboardCheck size={17} /><div><h4>{assignment.title}</h4><p>{assignment.instructions}</p></div></div>
                        {assignment.requirements?.length > 0 && <ul>{assignment.requirements.map((item) => <li key={item}>{item}</li>)}</ul>}
                        <SubmissionHistory items={submissions} kind="assignments" />
                        {canSubmit && <SubmissionForm label="Assignment" onSubmit={(form) => internshipService.submitAssignment(enrollment.id, assignment.id, form).then(loadData)} />}
                      </article>
                    })}
                  </div>
                </article>)}
              </section>

              <section className="internship-dashboard-section">
                <div className="internship-section-heading"><div><span className="eyebrow">PRACTICAL PROJECTS</span><h2>Build and submit</h2></div></div>
                {enrollment.projects?.map((project) => {
                  const submissions = enrollment.project_submissions.filter((item) => item.project_id === project.id)
                  const latest = submissions[submissions.length - 1]
                  const canSubmit = enrollment.status === 'ACTIVE' && (!latest || latest.status === 'RESUBMISSION_REQUIRED')
                  return <article className="internship-work-card" key={project.id}>
                    <div className="internship-work-heading"><FolderGit2 size={18} /><div><h3>{project.title}</h3><p>{project.problem_statement}</p></div></div>
                    <p>{project.instructions}</p>
                    {project.requirements?.length > 0 && <ul>{project.requirements.map((item) => <li key={item}>{item}</li>)}</ul>}
                    <SubmissionHistory items={submissions} kind="projects" />
                    {canSubmit && <SubmissionForm label="Project" linkLabel="GitHub repository or project link" onSubmit={(form) => internshipService.submitProject(enrollment.id, project.id, form).then(loadData)} />}
                  </article>
                })}
              </section>

              <section className="internship-completion-card">
                <BadgeCheck size={20} /><div><span className="eyebrow">COMPLETION ELIGIBILITY</span><h2>{enrollment.status === 'COMPLETED' ? 'Internship completed' : enrollment.completion_eligibility?.eligible ? 'Requirements met; awaiting mentor recommendation' : 'Keep progressing'}</h2>
                  {enrollment.completion_eligibility?.reasons?.length > 0 && <ul>{enrollment.completion_eligibility.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>}
                  {enrollment.certificate ? <>
                    <p>{enrollment.certificate.status === 'revoked' ? 'This certificate has been revoked.' : `Certificate ${enrollment.certificate.certificate_number} issued on ${new Date(enrollment.certificate.issued_at).toLocaleDateString()}.`}</p>
                    {certificateError && <p className="internship-error" role="alert">{certificateError}</p>}
                    {enrollment.certificate.status === 'issued' && <button className="button button-primary" type="button" onClick={() => downloadCertificate(enrollment.certificate.id)}>Download certificate PDF</button>}
                    <Link className="text-link" to={`/certificate-verification/${enrollment.certificate.verification_url.split('/').filter(Boolean).pop()}`}>Verify certificate</Link>
                  </> : <>
                    <p>{enrollment.certificate_eligibility?.eligible
                      ? enrollment.certificate_eligibility.issuance_enabled
                        ? 'All certificate requirements are verified.'
                        : 'All eligibility requirements are met; official certificate issuance is currently disabled.'
                      : 'Certificate issuance requires verified payment, elapsed program duration, approved required work, and assigned-mentor approval.'}</p>
                    {enrollment.certificate_eligibility?.reasons?.length > 0 && <ul>{enrollment.certificate_eligibility.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>}
                  </>}
                </div>
              </section>
            </>}
          </div>}
      <div className="internship-detail-footer"><FileText size={15} /> Submission history and mentor feedback are stored by the backend.</div>
    </div>
  )
}
