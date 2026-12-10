import { useCallback, useEffect, useState } from 'react'
import { BadgeCheck, ClipboardCheck, FolderGit2, Users } from 'lucide-react'
import { Navigate } from 'react-router-dom'
import { internshipService } from '../services/api'
import useAuth from '../hooks/useAuth'
import { dashboardPathForRole } from '../utils/roleNavigation'
import './InternshipsPage.css'

function SubmissionFile({ submission }) {
  const [error, setError] = useState('')

  async function download() {
    setError('')
    try {
      const result = await internshipService.downloadSubmission(
        submission.kind === 'assignment' ? 'assignments' : 'projects',
        submission.id,
      )
      const url = URL.createObjectURL(result.blob)
      const link = document.createElement('a')
      link.href = url
      link.download = result.filename || 'internship-submission'
      link.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  return <>
    <button className="internship-file-link" type="button" onClick={download}>Download {submission.attachment_name}</button>
    {error && <p className="internship-error" role="alert">{error}</p>}
  </>
}

function EvaluationForm({ submission, onEvaluated }) {
  const [score, setScore] = useState('')
  const [feedback, setFeedback] = useState('')
  const [decision, setDecision] = useState('APPROVED')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await internshipService.evaluate(submission.kind === 'assignment' ? 'assignments' : 'projects', submission.id, {
        score,
        feedback,
        decision,
      })
      await onEvaluated()
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="internship-evaluation-form" onSubmit={submit}>
      <label>Marks (out of {submission.max_score})<input type="number" min="0" max={submission.max_score} step="0.01" value={score} onChange={(event) => setScore(event.target.value)} required /></label>
      <label>Decision<select value={decision} onChange={(event) => setDecision(event.target.value)}><option value="APPROVED">Approve</option><option value="RESUBMISSION_REQUIRED">Request resubmission</option></select></label>
      <label>Feedback<textarea rows="3" maxLength="10000" value={feedback} onChange={(event) => setFeedback(event.target.value)} required /></label>
      {error && <p className="internship-error" role="alert">{error}</p>}
      <button className="button button-primary" type="submit" disabled={busy}>{busy ? 'Saving…' : 'Submit evaluation'}</button>
    </form>
  )
}

function CompletionRecommendation({ student, onRecommended }) {
  const [feedback, setFeedback] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const eligibility = student.completion_eligibility

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await internshipService.recommendCompletion(student.id, feedback)
      await onRecommended()
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="internship-mentor-completion">
      <div><strong>Completion eligibility</strong><span>{student.progress?.percentage || 0}% required work approved</span></div>
      {eligibility?.reasons?.length > 0 && <ul>{eligibility.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>}
      {eligibility?.eligible && <form onSubmit={submit}>
        <label>Final mentor feedback<textarea rows="3" value={feedback} onChange={(event) => setFeedback(event.target.value)} required /></label>
        {error && <p className="internship-error" role="alert">{error}</p>}
        <button className="button button-outline" disabled={busy}>{busy ? 'Saving…' : 'Recommend completion'}</button>
      </form>}
    </section>
  )
}

export default function MentorInternshipPage() {
  const { user } = useAuth()
  const [dashboard, setDashboard] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const loadDashboard = useCallback(async () => {
    const data = await internshipService.mentorDashboard()
    setDashboard(data)
  }, [])

  useEffect(() => {
    let active = true
    internshipService.mentorDashboard()
      .then((data) => active && setDashboard(data))
      .catch((requestError) => active && setError(requestError.message))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [])

  if (user?.role !== 'MENTOR') return <Navigate to={dashboardPathForRole(user?.role)} replace />
  return (
    <div className="container page-wrap internships-page">
      <header className="internship-hero internship-dashboard-hero">
        <span className="eyebrow">MENTOR WORKSPACE</span>
        <h1>Internship dashboard</h1>
        <p>Review only the students and programs assigned to your mentor profile.</p>
      </header>
      {error && <div className="internship-error" role="alert">{error}<button type="button" onClick={() => { setError(''); setLoading(true); loadDashboard().catch((requestError) => setError(requestError.message)).finally(() => setLoading(false)) }}>Retry</button></div>}
      {loading ? <div className="internship-empty" role="status">Loading assigned students…</div> : dashboard && <>
        <div className="internship-mentor-stats">
          <article><Users size={19} /><span>Assigned students</span><strong>{dashboard.assigned_students.length}</strong></article>
          <article><FolderGit2 size={19} /><span>Assigned programs</span><strong>{dashboard.assigned_programs.length}</strong></article>
          <article><ClipboardCheck size={19} /><span>Pending submissions</span><strong>{dashboard.pending_submissions.length}</strong></article>
        </div>
        <section className="internship-dashboard-section">
          <div className="internship-section-heading"><div><span className="eyebrow">REVIEW QUEUE</span><h2>Pending submissions</h2></div></div>
          {dashboard.pending_submissions.length ? <div className="internship-mentor-list">{dashboard.pending_submissions.map((submission) => (
            <article className="internship-mentor-card" key={`${submission.kind}-${submission.id}`}>
              <div className="internship-work-heading">{submission.kind === 'assignment' ? <ClipboardCheck size={18} /> : <FolderGit2 size={18} />}<div><span className="eyebrow">{submission.program_title} · {submission.student_name}</span><h3>{submission.title}</h3></div></div>
              <p>{submission.response_text || 'No written description included.'}</p>
              {submission.submission_url && <a href={submission.submission_url} target="_blank" rel="noreferrer">Open submission link</a>}
              {submission.attachment_name && <SubmissionFile submission={submission} />}
              <p className="internship-muted">Attempt {submission.attempt_number} · Submitted {new Date(submission.submitted_at).toLocaleString()}</p>
              <EvaluationForm submission={submission} onEvaluated={loadDashboard} />
            </article>
          ))}</div> : <div className="internship-empty">No submissions are waiting for review.</div>}
        </section>
        <section className="internship-dashboard-section">
          <div className="internship-section-heading"><div><span className="eyebrow">YOUR ASSIGNMENTS</span><h2>Assigned students</h2></div></div>
          {dashboard.assigned_students.length ? <div className="internship-mentor-list">{dashboard.assigned_students.map((student) => (
            <article className="internship-mentor-card" key={student.id}>
              <div className="internship-work-heading"><Users size={18} /><div><h3>{student.student_name}</h3><span>{student.student_username} · {student.program_title} · {student.plan_name}</span></div></div>
              <p>Internship period: {student.starts_at ? new Date(student.starts_at).toLocaleDateString() : '—'} – {student.ends_at ? new Date(student.ends_at).toLocaleDateString() : '—'}</p>
              <CompletionRecommendation student={student} onRecommended={loadDashboard} />
            </article>
          ))}</div> : <div className="internship-empty">No active students are currently assigned.</div>}
        </section>
        <aside className="internship-note"><BadgeCheck size={17} /><p>Marks and final recommendations are recorded as evaluation history. The mentor dashboard cannot issue official certificates or activate payments.</p></aside>
      </>}
    </div>
  )
}
