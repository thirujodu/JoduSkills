import { Atom, BrainCircuit, Braces, ChartNoAxesCombined, ChartPie, Code2, Coffee, Database, GitBranch, Globe2, Layers3, PanelsTopLeft, Puzzle } from 'lucide-react'
import { Link } from 'react-router-dom'

const icons = { Atom, BrainCircuit, Braces, ChartNoAxesCombined, ChartPie, Code2, Coffee, Database, GitBranch, Globe2, Layers3, PanelsTopLeft, Puzzle }

export default function CourseCard({ course }) {
  const Icon = icons[course.icon] || Code2
  const category = course.category?.name || course.category || 'Learning'
  const moduleCount = course.published_module_count ?? course.modules ?? 0
  const description = course.short_description || course.description
  const thumbnail = course.thumbnail
  const comingSoon = course.status === 'COMING_SOON'
  return (
    <article className="course-card">
      {thumbnail ? <img className="course-card-thumbnail" src={thumbnail} alt="" /> : <div className={`course-icon icon-${course.color || 'blue'}`}><Icon size={22} strokeWidth={1.8} /></div>}
      <div className="course-card-meta"><span>{category}</span><span>{course.difficulty || course.level}</span></div>
      <h3><Link to={`/courses/${course.slug}`}>{course.title}</Link></h3>
      <p>{description}</p>
      <div className="course-card-bottom">
        <span>{moduleCount} modules</span>
        <Link to={comingSoon ? `/courses/${course.slug}` : `/learn/${course.slug}`}>
          {comingSoon ? 'Coming soon' : 'Start learning'} <span aria-hidden="true">→</span>
        </Link>
      </div>
    </article>
  )
}
