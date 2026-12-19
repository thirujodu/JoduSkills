import { useEffect, useMemo, useState } from 'react'
import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import MiniProjectCard from '../components/MiniProjectCard'
import { miniProjectService } from '../services/api'

export default function MiniProjectsPage() {
  const [projects, setProjects] = useState([])
  const [courseFilter, setCourseFilter] = useState('')
  const [difficultyFilter, setDifficultyFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    let active = true
    miniProjectService.list()
      .then((data) => {
        if (!active) return
        if (!Array.isArray(data)) throw new Error('The Mini Projects response was not a list.')
        setProjects(data)
        setError('')
      })
      .catch((requestError) => {
        if (active) setError(requestError.message || 'Unable to load Mini Projects.')
      })
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [retry])

  const courses = useMemo(() => {
    const uniqueCourses = new Map()
    projects.forEach((project) => {
      if (project.course?.slug && project.course?.title) {
        uniqueCourses.set(project.course.slug, project.course.title)
      }
    })
    return [...uniqueCourses.entries()].map(([slug, title]) => ({ slug, title }))
  }, [projects])

  const filteredProjects = useMemo(() => projects.filter((project) => (
    (!courseFilter || project.course.slug === courseFilter)
    && (!difficultyFilter || project.difficulty === difficultyFilter)
  )), [courseFilter, difficultyFilter, projects])

  function clearFilters() {
    setCourseFilter('')
    setDifficultyFilter('')
  }

  return (
    <div className="container page-wrap mini-projects-page">
      <section className="page-intro">
        <span className="eyebrow">Learn by making</span>
        <h1>Mini Projects, real practice.</h1>
        <p>Explore optional projects from published courses and put your skills into practice.</p>
      </section>

      <div className="mini-project-filters" aria-label="Filter Mini Projects">
        <label>
          <span>Course</span>
          <select aria-label="Filter by course" value={courseFilter} onChange={(event) => setCourseFilter(event.target.value)}>
            <option value="">All courses</option>
            {courses.map((course) => <option value={course.slug} key={course.slug}>{course.title}</option>)}
          </select>
        </label>
        <label>
          <span>Difficulty</span>
          <select aria-label="Filter by difficulty" value={difficultyFilter} onChange={(event) => setDifficultyFilter(event.target.value)}>
            <option value="">All difficulties</option>
            <option value="BEGINNER">Beginner</option>
            <option value="INTERMEDIATE">Intermediate</option>
            <option value="ADVANCED">Advanced</option>
          </select>
        </label>
      </div>

      {loading
        ? <div className="route-loading" role="status">Loading Mini Projects…</div>
        : error
          ? <div className="empty-state" role="alert"><h2>Mini Projects unavailable</h2><p>{error}</p><button type="button" className="button button-outline" onClick={() => { setLoading(true); setRetry((value) => value + 1) }}>Try again</button></div>
          : projects.length === 0
            ? <div className="empty-state"><h2>No Mini Projects published yet</h2><p>Published course projects will appear here when they are available.</p><Link className="button button-outline" to="/courses">Browse courses <ArrowRight size={15} /></Link></div>
            : filteredProjects.length
              ? <><div className="catalog-result-row" aria-live="polite"><span>{filteredProjects.length} Mini Projects</span><span>Published course practice</span></div><div className="course-project-card-grid">{filteredProjects.map((project) => <MiniProjectCard project={project} courseSlug={project.course.slug} showCourse key={project.id} />)}</div></>
              : <div className="empty-state"><h2>No projects match these filters</h2><p>Try a different course or difficulty.</p><button type="button" className="button button-outline" onClick={clearFilters}>Clear filters</button></div>}
    </div>
  )
}
