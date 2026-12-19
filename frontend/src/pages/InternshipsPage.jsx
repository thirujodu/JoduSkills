import { useEffect, useState } from 'react'
import { ArrowLeft, ArrowRight, BookOpen, Check, ClipboardCheck, Code2, ShieldCheck } from 'lucide-react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { courseService, internshipService } from '../services/api'
import useAuth from '../hooks/useAuth'
import './InternshipsPage.css'

const paidInternshipEnrollmentEnabled = import.meta.env.VITE_ENABLE_PAID_INTERNSHIP_ENROLLMENT === 'true'
const publicRegistrationEnabled = import.meta.env.VITE_ENABLE_PUBLIC_REGISTRATION === 'true'
  || (import.meta.env.DEV && import.meta.env.VITE_ENABLE_PUBLIC_REGISTRATION !== 'false')

function formatPrice(price, currency = 'INR') {
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency, maximumFractionDigits: 0 }).format(Number(price))
}

function ProgramCard({ program }) {
  return (
    <article className="internship-program-card">
      <div className="internship-card-icon"><Code2 size={20} /></div>
      <span className="eyebrow">{program.course_title}</span>
      <h2>{program.title}</h2>
      <p>{program.description}</p>
      <div className="internship-card-plans">
        {program.plans.map((plan) => <span key={plan.id}>{plan.duration_days} days · {formatPrice(plan.price, plan.currency)}</span>)}
      </div>
      <Link className="button button-primary" to={`/internships/${program.slug}`}>View program <ArrowRight size={16} /></Link>
    </article>
  )
}

function ProgramDetails({
  program,
  selectedPlan,
  onSelectPlan,
  selectedPlanDetail,
  curriculumStatus,
  curriculumError,
  onEnroll,
  eligibility,
  eligibilityStatus,
  eligibilityError,
  onRetryEligibility,
  courseLearning,
  busy,
  error,
  user,
  returnTo,
}) {
  const plans = program.plans || []
  return (
    <>
      <Link className="internship-back-link" to="/internships"><ArrowLeft size={15} /> All internships</Link>
      <header className="internship-hero internship-detail-hero">
        <span className="eyebrow">{program.course_title} · DATABASE-BACKED PROGRAM</span>
        <h1>{program.title}</h1>
        <p>{program.description}</p>
        {program.eligibility_summary && <div className="internship-note"><ShieldCheck size={17} />{program.eligibility_summary}</div>}
      </header>

      <section className="internship-plans-section" aria-labelledby="internship-plan-heading">
        <div className="internship-section-heading"><div><span className="eyebrow">CHOOSE YOUR PATH</span><h2 id="internship-plan-heading">Select a plan</h2></div></div>
        <div className="internship-plan-grid">
          {plans.map((plan) => (
            <button
              className={`internship-plan-card ${selectedPlan?.slug === plan.slug ? 'internship-plan-selected' : ''}`}
              key={plan.id}
              type="button"
              onClick={() => onSelectPlan(plan)}
              aria-pressed={selectedPlan?.slug === plan.slug}
            >
              <span className="eyebrow">{plan.name}</span>
              <strong>{formatPrice(plan.price, plan.currency)}</strong>
              <span>{plan.duration_days}-day structured internship</span>
              <span className="internship-plan-check"><Check size={16} /></span>
            </button>
          ))}
        </div>
      </section>

      {selectedPlan && (
        <section className="internship-curriculum-section">
          <div className="internship-section-heading"><div><span className="eyebrow">{selectedPlan.name.toUpperCase()}</span><h2>Weekly curriculum</h2></div></div>
          {curriculumStatus === 'loading' ? <p className="internship-muted">Loading the published curriculum…</p>
            : curriculumStatus === 'error' ? <p className="internship-error" role="alert">{curriculumError}</p>
              : selectedPlanDetail?.modules?.length ? (
            <div className="internship-week-list">
              {selectedPlanDetail.modules.map((module) => (
                <article className="internship-week-card" key={module.id}>
                  <span className="internship-week-number">WEEK {module.week_number}</span>
                  <div><h3>{module.title}</h3><p>{module.lesson_content}</p>
                    <strong>Learning goals</strong><p>{module.learning_objectives}</p>
                    {module.assignments?.length > 0 && <ul>{module.assignments.map((assignment) => <li key={assignment.id}><ClipboardCheck size={15} /><span><b>{assignment.title}</b><small>{assignment.instructions}</small></span></li>)}</ul>}
                  </div>
                </article>
              ))}
            </div>
              ) : <p className="internship-muted">No published weekly curriculum is available for this plan.</p>}
          {['ready', 'empty'].includes(curriculumStatus) && selectedPlanDetail?.projects?.length > 0 && (
            <div className="internship-project-preview">
              <span className="eyebrow">PRACTICAL PROJECT</span>
              {selectedPlanDetail.projects.map((project) => <article key={project.id}><h3>{project.title}</h3><p>{project.problem_statement}</p></article>)}
            </div>
          )}
        </section>
      )}

      <section className="internship-enroll-panel">
        <div><span className="eyebrow">NEXT STEP</span><h2>{paidInternshipEnrollmentEnabled ? 'Check eligibility and enroll' : 'Enrollment is coming soon'}</h2><p>{paidInternshipEnrollmentEnabled ? 'Enrollment is available only after eligibility is verified by Django.' : 'This page is for program information only. Paid internship enrollment and payment are not available yet.'}</p></div>
        <div className="internship-enroll-actions">
          {paidInternshipEnrollmentEnabled && eligibility && <div className={`internship-eligibility ${eligibility.eligible ? 'eligible' : ''}`} role="status">
            <strong>{eligibility.eligible ? 'Eligible to enroll' : 'Eligibility not met yet'}</strong>
            {eligibility.reasons?.map((reason) => <span key={reason}>{reason}</span>)}
          </div>}
          {paidInternshipEnrollmentEnabled && error && <p className="internship-error" role="alert">{error}</p>}
          {!paidInternshipEnrollmentEnabled ? <p className="internship-muted" role="status">Coming Soon</p>
            : !user ? <div className="internship-auth-actions">
              <Link className="button button-primary" to={`/login?returnTo=${encodeURIComponent(returnTo)}`}>Sign in to check eligibility <ArrowRight size={16} /></Link>
              {publicRegistrationEnabled && <Link className="button button-outline" to={`/register?returnTo=${encodeURIComponent(returnTo)}`}>Create account <ArrowRight size={16} /></Link>}
            </div>
            : user.role !== 'STUDENT' ? <p className="internship-muted">Student accounts can enroll in internship programs.</p>
              : eligibilityStatus === 'loading' ? <p className="internship-muted" role="status">Checking course progress and internship eligibility…</p>
                : eligibilityStatus === 'error' ? <button className="button button-primary" type="button" onClick={onRetryEligibility}>Retry eligibility check <ArrowRight size={16} /></button>
                  : eligibility?.eligible ? <button className="button button-primary" disabled={busy || !selectedPlan} onClick={onEnroll}>
                    {busy ? 'Creating secure enrollment…' : 'Enroll and Continue to Payment'} <ArrowRight size={16} />
                  </button>
                    : eligibility?.course_completion_required && courseLearning?.enrolled === false
                      ? <Link className="button button-primary" to={`/courses/${program.course_slug}`}>Go to Course <ArrowRight size={16} /></Link>
                      : eligibility?.course_completion_required && courseLearning?.enrolled
                        && courseLearning.course_progress?.total > courseLearning.course_progress?.completed
                        ? <Link className="button button-primary" to={`/learn/${program.course_slug}`}>Continue Learning <ArrowRight size={16} /></Link>
                        : <p className="internship-muted">Enrollment is unavailable until Django confirms that all requirements are met.</p>}
          {paidInternshipEnrollmentEnabled && user?.role === 'STUDENT' && eligibilityError && <p className="internship-error" role="alert">{eligibilityError}</p>}
        </div>
      </section>
    </>
  )
}

export default function InternshipsPage() {
  const { programSlug } = useParams()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { user } = useAuth()
  const [programs, setPrograms] = useState([])
  const [program, setProgram] = useState(null)
  const selectedPlanSlug = searchParams.get('plan')
  const selectedPlan = program?.plans.find((plan) => plan.slug === selectedPlanSlug) || program?.plans[0] || null
  const activePlanSlug = selectedPlan?.slug
  const [selectedPlanDetail, setSelectedPlanDetail] = useState(null)
  const [curriculumStatus, setCurriculumStatus] = useState('idle')
  const [curriculumError, setCurriculumError] = useState('')
  const [eligibility, setEligibility] = useState(null)
  const [eligibilityState, setEligibilityState] = useState({ key: '', status: 'idle', courseLearning: null, error: '' })
  const [eligibilityRetry, setEligibilityRetry] = useState(0)
  const eligibilityKey = `${programSlug}:${activePlanSlug || ''}:${user?.id || ''}:${eligibilityRetry}`
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [loadedDetailsKey, setLoadedDetailsKey] = useState('')
  const returnTo = programSlug && activePlanSlug
    ? `/internships/${programSlug}?plan=${encodeURIComponent(activePlanSlug)}`
    : programSlug ? `/internships/${programSlug}` : '/internships'

  useEffect(() => {
    let active = true
    if (programSlug) {
      internshipService.program(programSlug)
        .then((data) => {
          if (!active) return
          setProgram(data)
          setSelectedPlanDetail(null)
          setLoadedDetailsKey('')
          setCurriculumStatus('idle')
          setCurriculumError('')
          setError('')
        })
        .catch((requestError) => active && setError(requestError.message))
    } else {
      internshipService.programs()
        .then((data) => {
          if (!active) return
          setPrograms(data)
          setError('')
          setProgram(null)
          setSelectedPlanDetail(null)
          setLoadedDetailsKey('')
          setCurriculumStatus('idle')
          setCurriculumError('')
        })
        .catch((requestError) => active && setError(requestError.message))
    }
    return () => { active = false }
  }, [programSlug])

  useEffect(() => {
    if (!programSlug || !activePlanSlug || program?.slug !== programSlug) return
    const controller = new AbortController()
    const requestKey = `${programSlug}:${activePlanSlug}`
    internshipService.program(programSlug, activePlanSlug, { signal: controller.signal })
      .then((data) => {
        if (controller.signal.aborted) return
        setSelectedPlanDetail(data)
        setLoadedDetailsKey(requestKey)
        setCurriculumStatus(data.modules?.length ? 'ready' : 'empty')
      })
      .catch((requestError) => {
        if (controller.signal.aborted) return
        setSelectedPlanDetail(null)
        setLoadedDetailsKey(requestKey)
        setCurriculumStatus('error')
        setCurriculumError(requestError.message || 'Unable to load the published curriculum. Please try again.')
      })
    return () => controller.abort()
  }, [programSlug, activePlanSlug, program?.slug])

  useEffect(() => {
    if (!paidInternshipEnrollmentEnabled || user?.role !== 'STUDENT' || !programSlug || !activePlanSlug || program?.slug !== programSlug || !program.course_slug) return
    let active = true
    const key = eligibilityKey
    Promise.all([
      internshipService.eligibility(programSlug, activePlanSlug),
      courseService.curriculum(program.course_slug),
    ])
      .then(([data, courseData]) => {
        if (!active) return
        setEligibility(data)
        setEligibilityState({ key, status: 'ready', courseLearning: courseData, error: '' })
      })
      .catch((requestError) => active && setEligibilityState({
        key,
        status: 'error',
        courseLearning: null,
        error: requestError.message || 'Unable to check course progress and internship eligibility. Please try again.',
      }))
    return () => { active = false }
  }, [user, user?.role, programSlug, activePlanSlug, program?.slug, program?.course_slug, eligibilityKey])

  const visibleProgram = program?.slug === programSlug ? program : null
  const visibleEligibilityState = eligibilityState.key === eligibilityKey ? eligibilityState : null
  const visibleEligibility = eligibility?.program === programSlug && eligibility?.plan === selectedPlan?.slug
    ? eligibility
    : null
  const detailRequestKey = activePlanSlug ? `${programSlug}:${activePlanSlug}` : ''
  const visibleCurriculumStatus = detailRequestKey && loadedDetailsKey !== detailRequestKey
    ? 'loading'
    : curriculumStatus

  async function enroll() {
    if (!paidInternshipEnrollmentEnabled || !program || !selectedPlan) return
    setBusy(true)
    setError('')
    try {
      const eligibilityResult = await internshipService.eligibility(program.slug, selectedPlan.slug)
      setEligibility(eligibilityResult)
      if (!eligibilityResult.eligible) return
      const enrollment = await internshipService.enroll(program.slug, selectedPlan.slug)
      navigate(`/my-internship?enrollment=${enrollment.id}`)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="container page-wrap internships-page">
      {!programSlug ? <>
        <header className="internship-hero">
          <span className="eyebrow">PRACTICAL EXPERIENCE, WITH GUIDANCE</span>
          <h1>Make learning tangible.</h1>
          <p>Choose a guided Python internship built around real weekly work, reviewed assignments, and a practical project.</p>
          <div className="internship-value-row">{[[Code2, 'Learn by building'], [ClipboardCheck, 'Get practical feedback'], [ShieldCheck, 'Earn on merit']].map(([Icon, text]) => <span key={text}><Icon size={17} />{text}</span>)}</div>
        </header>
        {error ? <div className="internship-error" role="alert">{error}</div>
          : programs.length ? <section className="internship-program-grid" aria-label="Published internship programs">{programs.map((item) => <ProgramCard key={item.id} program={item} />)}</section>
            : <div className="internship-empty">{busy ? 'Loading published programs…' : 'No published internship programs are currently available.'}</div>}
        <aside className="internship-note"><ShieldCheck size={18} /><p><strong>Payment and certificates remain disabled.</strong> Enrollment does not activate until payment is securely verified. Official certificate issuance is not available.</p></aside>
      </> : visibleProgram ? (
        <ProgramDetails
          program={visibleProgram}
          selectedPlan={selectedPlan}
          onSelectPlan={(plan) => navigate(`/internships/${program.slug}?plan=${encodeURIComponent(plan.slug)}`, { replace: true })}
          selectedPlanDetail={selectedPlanDetail}
          curriculumStatus={visibleCurriculumStatus}
          curriculumError={curriculumError}
          onEnroll={enroll}
          eligibilityStatus={visibleEligibilityState?.status || 'loading'}
          eligibilityError={visibleEligibilityState?.error}
          onRetryEligibility={() => setEligibilityRetry((retry) => retry + 1)}
          courseLearning={visibleEligibilityState?.courseLearning}
          eligibility={visibleEligibility}
          busy={busy}
          error={error}
          user={user}
          returnTo={returnTo}
        />
      ) : <div className="internship-empty">{error || 'Loading published internship details…'}<Link to="/internships">Browse internships</Link></div>}
      {visibleProgram && <div className="internship-detail-footer"><BookOpen size={16} /> Course content and completion requirements are verified by the JoduSkills learning backend.</div>}
    </div>
  )
}
