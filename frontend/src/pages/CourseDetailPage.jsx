import { useEffect, useState } from 'react'
import { ArrowRight, BadgeCheck, BookOpen, CheckCircle2, Clock3, GraduationCap, PlayCircle } from 'lucide-react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import MiniProjectCard from '../components/MiniProjectCard'
import { courseService, learningService } from '../services/api'
import useAuth from '../hooks/useAuth'
import NotFoundPage from './NotFoundPage'

export default function CourseDetailPage() {
  const { slug } = useParams()
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const [course, setCourse] = useState(null)
  const [curriculum, setCurriculum] = useState(null)
  const [projects, setProjects] = useState([])
  const [activeCourseTab, setActiveCourseTab] = useState('topics')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    async function loadCourse() {
      setActiveCourseTab(searchParams.get('tab') === 'projects' ? 'projects' : 'topics')
      setProjects([])
      try {
        const courseData = await courseService.get(slug)
        const [curriculumData, projectData] = courseData.status === 'COMING_SOON'
          ? [null, []]
          : await Promise.all([
            courseService.curriculum(slug).catch((error) => {
              if (error.status === 403) return null
              throw error
            }),
            courseService.projects(slug).catch((error) => {
              if (error.status === 403) return []
              throw error
            }),
          ])
        if (!active) return
        setCourse(courseData)
        setCurriculum(curriculumData)
        setProjects(projectData)
      } catch (requestError) {
        if (active) setError(requestError.status === 404 ? 'This course is unavailable or unpublished.' : requestError.message)
      } finally {
        if (active) setLoading(false)
      }
    }
    loadCourse()
    return () => { active = false }
  }, [slug, searchParams, user])

  async function startLearning() {
    if (course?.status === 'COMING_SOON') return
    if (!user) {
      const firstTopic = (curriculum?.topics || curriculum?.modules?.flatMap((module) => module.topics || []) || [])[0]
      navigate(firstTopic ? `/learn/${slug}?topic=${firstTopic.topic_id || firstTopic.id}` : `/learn/${slug}`)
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
      const firstTopic = enrollment.first_topic || (data.topics || data.modules?.flatMap((module) => module.topics || []) || []).find((topic) => topic.is_accessible)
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
  const comingSoon = course.status === 'COMING_SOON'
  const topics = curriculum?.topics || curriculum?.modules?.flatMap((module) => module.topics || []) || []

  return (
    <div className="container page-wrap">
      <div className="breadcrumbs"><Link to="/">Home</Link><span>/</span><Link to="/courses">Courses</Link><span>/</span><span>{course.title}</span></div>
      <section className="course-detail-hero">
        <div className="course-detail-copy">
          <span className="eyebrow">{comingSoon ? 'COMING SOON · ' : ''}{category} · {course.difficulty}</span>
          <h1>{course.title}</h1>
          <p>{course.description}</p>
          <div className="detail-meta">
            <span><BookOpen size={16} /> {topics.length} published topics</span>
            <span><Clock3 size={16} /> {course.estimated_duration_minutes ? `${course.estimated_duration_minutes} minutes` : 'Learn at your own pace'}</span>
            <span><GraduationCap size={17} /> {course.difficulty} level</span>
          </div>
          {comingSoon
            ? <p className="course-coming-soon-notice">This course is being prepared. Learning access will open after publication.</p>
            : <button type="button" className="button button-primary" onClick={startLearning}>{isEnrolled ? 'Continue learning' : 'Start learning'} <ArrowRight size={16} /></button>}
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
          <div className="course-detail-tabs" role="tablist" aria-label="Course content">
            <button type="button" role="tab" aria-selected={activeCourseTab === 'topics'} className={activeCourseTab === 'topics' ? 'active' : ''} onClick={() => setActiveCourseTab('topics')}>Topics <span>{topics.length}</span></button>
            <button type="button" role="tab" aria-selected={activeCourseTab === 'projects'} className={activeCourseTab === 'projects' ? 'active' : ''} onClick={() => setActiveCourseTab('projects')}>Mini Projects <span>{projects.length}</span></button>
          </div>
          {activeCourseTab === 'topics'
            ? <section role="tabpanel" aria-label="Topics">
              <span className="eyebrow">COURSE OUTLINE</span>
              <h2 className="curriculum-title">What’s inside the course</h2>
              <div className="curriculum-list">
                {topics.length ? topics.map((topic, index) => {
                  const content = <>
                    <span className="chapter-number">{String(index + 1).padStart(2, '0')}</span>
                    <span>{topic.title}</span>
                    <span className="curriculum-duration">{topic.estimated_read_time || topic.estimated_read_time_minutes || 0} min</span>
                  </>
                  return <Link className="curriculum-row" to={`/learn/${course.slug}?topic=${topic.topic_id || topic.id}`} key={topic.topic_id || topic.id}>{content}</Link>
                }) : <p>Published curriculum is not available yet.</p>}
              </div>
            </section>
            : <section className="course-mini-projects" role="tabpanel" aria-label="Mini Projects">
              <span className="eyebrow">MINI PROJECTS</span>
              <h2>Put your skills into practice</h2>
              {projects.length
                ? <div className="course-project-card-grid">{projects.map((project) => <MiniProjectCard project={project} courseSlug={course.slug} key={project.id} />)}</div>
                : <div className="course-projects-empty"><p>No published mini projects are available for this course yet.</p></div>}
            </section>}
        </div>

        <aside className="detail-aside">
          <div className="aside-card">
            <span className="eyebrow">COURSE SNAPSHOT</span>
            <h3>Start with the fundamentals</h3>
            <p>Explore the course lessons, practice the examples, and build your skills one topic at a time.</p>
            {comingSoon
              ? <p className="course-coming-soon-notice">Learning access will open after publication.</p>
              : <button type="button" className="button button-primary button-full" onClick={startLearning}>{isEnrolled ? 'Continue this course' : 'Start this course'} <ArrowRight size={16} /></button>}
            <Link className="aside-login" to="/courses">Browse all courses</Link>
          </div>
        </aside>
      </div>
    </div>
  )
}
