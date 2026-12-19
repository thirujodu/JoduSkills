import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import MiniProjectThumbnail from './MiniProjectThumbnail'

export default function MiniProjectCard({ project, courseSlug, showCourse = false }) {
  return (
    <article className="course-project-card">
      {project.thumbnail_url && <MiniProjectThumbnail projectId={project.id} alt="" />}
      <div className="course-project-card-content">
        <span className="eyebrow">{project.difficulty}{project.estimated_duration ? ` · ${project.estimated_duration} min` : ''}</span>
        <h3>{project.title}</h3>
        {showCourse && <Link className="mini-project-course-link" to={`/courses/${courseSlug}`}>{project.course.title}</Link>}
        <p>{project.description || 'Explore the project instructions and requirements.'}</p>
        <Link className="button button-outline" to={`/courses/${courseSlug}/projects/${project.id}`}>View Project <ArrowRight size={14} /></Link>
      </div>
    </article>
  )
}
