import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Search, SlidersHorizontal } from 'lucide-react'
import CourseCard from '../components/CourseCard'
import { courseService } from '../services/api'

export default function CoursesPage() {
  const [params, setParams] = useSearchParams()
  const [category, setCategory] = useState('All topics')
  const [categories, setCategories] = useState(['All topics'])
  const [courses, setCourses] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [query, setQuery] = useState(params.get('q') || '')
  useEffect(() => {
    let active = true
    Promise.all([
      courseService.categories(),
      courseService.list({ search: query, difficulty: '' }),
    ]).then(([categoryData, courseData]) => {
      if (!active) return
      const categoryItems = Array.isArray(categoryData) ? categoryData : categoryData.results || []
      const courseItems = Array.isArray(courseData) ? courseData : courseData.results || []
      setCategories(['All topics', ...categoryItems.map((item) => item.name)])
      setCourses(courseItems)
      setError('')
    }).catch((requestError) => active && setError(requestError.message || 'Unable to load courses.'))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [query])
  const filtered = useMemo(() => courses.filter((course) => {
    const courseCategory = course.category?.name || course.category
    return category === 'All topics' || courseCategory === category
  }), [category, courses])

  function updateQuery(value) {
    setQuery(value)
    if (value) setParams({ q: value }, { replace: true })
    else setParams({}, { replace: true })
  }

  return (
    <div className="container page-wrap">
      <section className="page-intro"><span className="eyebrow">Explore learning paths</span><h1>Find your next skill.</h1><p>Start with the fundamentals, then follow your curiosity into a new field.</p><div className="catalog-search"><Search size={18} /><input value={query} onChange={(event) => updateQuery(event.target.value)} placeholder="Try Python, web development, data..." aria-label="Search courses" /><kbd>⌘ K</kbd></div></section>
      <div className="catalog-toolbar">
        <div className="filter-label"><SlidersHorizontal size={17} /> Browse by topic</div>
        <div className="filter-pills" role="group" aria-label="Filter by topic">{categories.map((item) => <button type="button" className={category === item ? 'filter-pill active' : 'filter-pill'} key={item} onClick={() => setCategory(item)}>{item}</button>)}</div>
      </div>
      <div className="catalog-result-row"><span>{filtered.length} courses to explore</span><span>Learn at your own pace <span aria-hidden="true">·</span> Practical by design</span></div>
      {loading ? <div className="route-loading" role="status">Loading courses…</div> : error ? <div className="empty-state"><h2>Courses unavailable</h2><p>{error}</p><button className="button button-outline" onClick={() => window.location.reload()}>Retry</button></div> : filtered.length ? <div className="course-grid catalog-grid">{filtered.map((course) => <CourseCard course={course} key={course.slug} />)}</div> : <div className="empty-state"><Search size={24} /><h2>No courses found</h2><p>Try a different search or choose another topic.</p><button className="button button-outline" onClick={() => { updateQuery(''); setCategory('All topics') }}>Clear filters</button></div>}
    </div>
  )
}
