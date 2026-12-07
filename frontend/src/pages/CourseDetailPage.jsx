import { useEffect, useState } from 'react'
import { ArrowRight, BadgeCheck, BookOpen, CheckCircle2, Clock3, GraduationCap, PlayCircle } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { courseService, learningService } from '../services/api'
import useAuth from '../hooks/useAuth'
import NotFoundPage from './NotFoundPage'

export default function CourseDetailPage() {
  const { slug } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const [course, setCourse] = useState(null)
  const [curriculum, setCurriculum] = useState(null)
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([
      courseService.get(slug),
      courseService.curriculum(slug).catch((error) => {
        if (error.status === 403) return null
        throw error
      }),
      courseService.projects(slug),
    ])
      .then(([courseData, curriculumData, projectData]) => {
        if (!active) return
        setCourse(courseData)
        setCurriculum(curriculumData)
        setProjects(projectData)
      })
      .catch((requestError) => active && setError(requestError.status === 404 ? 'This course is unavailable or unpublished.' : requestError.message))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [slug, user])

  async function startLearning() {
    if (!user) {
      navigate('/login', { state: { from: `/courses/${slug}` } })
      return
    }
    try {
      const enrollment = await learningService.enroll(slug)
      const [data, projectData] = await Promise.all([
        courseService.curriculum(slug),
        courseService.projects(slug),
      ])
      setCurriculum(data)
      setProjects(projectData)
      const firstTopic = enrollment.first_topic || data.modules?.flatMap((module) => module.topics || []).find((topic) => topic.is_accessible)
      navigate(firstTopic?.topic_id ? `/learn/${slug}?topic=${firstTopic.topic_id}` : `/learn/${slug}`)
    } catch (requestError) {
      setError(requestError.message || 'Unable to start this course.')
    }
  }

  if (loading) return <div className="route-loading" role="status">Loading course…</div>
  if (!course) return <NotFoundPage />
  if (error) return <div className="empty-state"><h2>Course unavailable</h2><p>{error}</p><Link className="button button-outline" to="/courses">Browse courses</Link></div>
  const category = course.category?.name || course.category
  const outcomes = course.learning_outcomes ? course.learning_outcomes.split('\n').filter(Boolean) : []
  const isEnrolled = curriculum?.enrolled === true

  return (
    <div className="container page-wrap">
      <div className="breadcrumbs"><Link to="/">Home</Link><span>/</span><Link to="/courses">Courses</Link><span>/</span><span>{course.title}</span></div>
      <section className="course-detail-hero">
        <div className="course-detail-copy">
          <span className="eyebrow">{category} · {course.difficulty}</span>
          <h1>{course.title}</h1>
          <p>{course.description}</p>
          <div className="detail-meta">
            <span><BookOpen size={16} /> {curriculum?.modules?.length || 0} published modules</span>
            <span><Clock3 size={16} /> {course.estimated_duration_minutes ? `${course.estimated_duration_minutes} minutes` : 'Learn at your own pace'}</span>
            <span><GraduationCap size={17} /> {course.difficulty} level</span>
          </div>
          <button type="button" className="button button-primary" onClick={startLearning}>{isEnrolled ? 'Continue learning' : 'Start learning'} <ArrowRight size={16} /></button>
        </div>
        <div className="detail-visual" aria-hidden="true">
          <div className="detail-orbit" />
          <div className="detail-play"><PlayCircle size={60} strokeWidth={1.3} /></div>
          <div className="detail-card-float"><BadgeCheck size={18} /><span>Course overview</span></div>
        </div>
      </section>

      <div className="course-detail-columns">
        <div className="detail-main">
          <span className="eyebrow">LEARNING OUTCOMES</span>
          <h2>What you’ll learn</h2>
          <div className="outcome-grid">
            {outcomes.length ? outcomes.map((outcome) => <div key={outcome}><CheckCircle2 size={18} />{outcome}</div>) : <p>Learning outcomes are not published yet.</p>}
          </div>
          <span className="eyebrow">COURSE OUTLINE</span>
          <h2 className="curriculum-title">What’s inside the course</h2>
          <div className="curriculum-list">
            {curriculum?.modules?.length ? curriculum.modules.flatMap((module, moduleIndex) => module.topics.map((topic, topicIndex) => {
              const content = <>
                <span className="chapter-number">{String(moduleIndex + 1).padStart(2, '0')}.{String(topicIndex + 1).padStart(2, '0')}</span>
                <span>{topic.title}</span>
                <span className="curriculum-duration">{topic.estimated_read_time || topic.estimated_read_time_minutes || 0} min</span>
              </>
              const key = `${module.id}-${topic.topic_id || topic.id}`
              return isEnrolled
                ? <Link className="curriculum-row" to={`/learn/${course.slug}?topic=${topic.topic_id || topic.id}`} key={key}>{content}</Link>
                : <div className="curriculum-row" key={key}>{content}</div>
            })) : <p>Published curriculum is not available yet.</p>}
          </div>
          <span className="eyebrow">MINI PROJECTS</span>
          <h2>Put your skills into practice</h2>
          <div className="curriculum-list">
            {projects.length ? projects.map((project, index) => (
              <article className="curriculum-row" key={project.id}>
                <span className="chapter-number">{String(index + 1).padStart(2, '0')}</span>
                <span>{project.title}<small>{project.description}</small></span>
                <span className="curriculum-duration">{project.estimated_duration} min</span>
              </article>
            )) : <p>No published mini projects yet.</p>}
          </div>
        </div>

        <aside className="detail-aside">
          <div className="aside-card">
            <span className="eyebrow">COURSE SNAPSHOT</span>
            <h3>Start with the fundamentals</h3>
            <p>Explore the course lessons, practice the examples, and build your skills one topic at a time.</p>
            <button type="button" className="button button-primary button-full" onClick={startLearning}>{isEnrolled ? 'Continue this course' : 'Start this course'} <ArrowRight size={16} /></button>
            <Link className="aside-login" to="/courses">Browse all courses</Link>
          </div>
        </aside>
      </div>
    </div>
  )
}
