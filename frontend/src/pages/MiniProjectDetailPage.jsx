import { useEffect, useState } from 'react'
import { ArrowLeft, Clock3, GraduationCap } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import CodeBlock from '../components/learning/CodeBlock'
import MiniProjectThumbnail from '../components/MiniProjectThumbnail'
import { courseService } from '../services/api'

function ListSection({ title, items, ordered = false }) {
  if (!items?.length) return null
  const List = ordered ? 'ol' : 'ul'
  return <section className="project-detail-section">
    <h2>{title}</h2>
    <List>{items.map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}</List>
  </section>
}

export default function MiniProjectDetailPage() {
  const { slug, projectId } = useParams()
  const [course, setCourse] = useState(null)
  const [project, setProject] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    async function loadProject() {
      setLoading(true)
      setError('')
      try {
        const [courseData, projectData] = await Promise.all([
          courseService.get(slug),
          courseService.project(projectId),
        ])
        if (projectData.course?.slug !== slug) throw new Error('This project does not belong to this course.')
        if (!active) return
        setCourse(courseData)
        setProject(projectData)
      } catch (requestError) {
        if (active) setError(requestError.message || 'This mini project is unavailable.')
      } finally {
        if (active) setLoading(false)
      }
    }
    loadProject()
    return () => { active = false }
  }, [slug, projectId])

  if (loading) return <div className="route-loading" role="status">Loading mini project…</div>
  if (!project || error) return <div className="container page-wrap"><div className="empty-state"><h2>Mini project unavailable</h2><p>{error || 'This project is unpublished or no longer available.'}</p><Link className="button button-outline" to={`/courses/${slug}`}>Back to course</Link></div></div>

  const implementationSteps = String(project.instructions || '').split(/\r?\n/).map((step) => step.trim()).filter(Boolean)

  return <main className="container page-wrap mini-project-detail-page">
    <nav className="breadcrumbs" aria-label="Breadcrumb">
      <Link to="/courses">Courses</Link><span>/</span><Link to={`/courses/${slug}?tab=projects`}>{course?.title || 'Course'} · Mini Projects</Link><span>/</span><span>{project.title}</span>
    </nav>
    <Link className="project-detail-back" to={`/courses/${slug}?tab=projects`}><ArrowLeft size={15} /> Back to Mini Projects</Link>
    <article className="mini-project-detail">
      {project.thumbnail_url && <MiniProjectThumbnail projectId={project.id} className="mini-project-detail-thumbnail" alt={project.title} />}
      <header className="mini-project-detail-header">
        <span className="eyebrow">MINI PROJECT · {course?.title}</span>
        <h1>{project.title}</h1>
        <p>{project.description}</p>
        <div className="project-detail-meta">
          <span><GraduationCap size={15} /> {project.difficulty}</span>
          {project.estimated_duration > 0 && <span><Clock3 size={15} /> {project.estimated_duration} minutes</span>}
        </div>
      </header>
      {project.prerequisite_topic && <p className="project-prerequisite"><strong>Suggested prerequisite:</strong> {project.prerequisite_topic.title}</p>}
      {project.overview && <section className="project-detail-section"><h2>Project overview</h2><p>{project.overview}</p></section>}
      <ListSection title="Skills required" items={project.skills_required} />
      <ListSection title="Learning objectives" items={project.learning_objectives} />
      <ListSection title="Requirements" items={project.requirements} />
      <ListSection title="Implementation steps" items={implementationSteps} ordered />
      {project.source_code && <section className="project-detail-section"><h2>Code example</h2><CodeBlock code={project.source_code} language={project.technologies?.[0] || 'python'} label="project-example" /></section>}
      {project.expected_result && <section className="project-detail-section"><h2>Expected output</h2><pre className="project-expected-output"><code>{project.expected_result}</code></pre></section>}
      {project.screenshots?.length > 0 && <section className="project-detail-section"><h2>Screenshots</h2><div className="project-detail-screenshots">{project.screenshots.map((screenshot) => <figure key={screenshot.url}><img src={screenshot.url} alt={screenshot.caption || `${project.title} screenshot`} />{screenshot.caption && <figcaption>{screenshot.caption}</figcaption>}</figure>)}</div></section>}
      {project.attachments?.length > 0 && <section className="project-detail-section"><h2>Attachments</h2><ul className="project-detail-attachments">{project.attachments.map((attachment) => <li key={attachment.url}><a href={attachment.url} target="_blank" rel="noreferrer">{attachment.title || attachment.url}</a></li>)}</ul></section>}
      {project.additional_challenges?.length > 0 && <ListSection title="Additional challenges" items={project.additional_challenges} />}
      {project.sample_solution && <details className="project-sample-solution"><summary>Show sample solution</summary><CodeBlock code={project.sample_solution} language={project.technologies?.[0] || 'python'} label="sample-solution" /></details>}
    </article>
  </main>
}
