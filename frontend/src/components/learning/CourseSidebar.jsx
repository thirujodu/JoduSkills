import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, BookOpen, ChevronDown, ChevronRight, Search, X } from 'lucide-react'
import TopicProgressIndicator from './TopicProgressIndicator'

export default function CourseSidebar({
  courseTitle,
  modules,
  activeTopicSlug,
  expandedModuleSlugs,
  topicStatuses,
  requiredTopics,
  overallProgress,
  completedTopicSlugs,
  onToggleModule,
  onSelectTopic,
  progressError,
  onClose,
  open,
}) {
  const [query, setQuery] = useState('')
  const completedTopics = useMemo(() => new Set(completedTopicSlugs), [completedTopicSlugs])
  const filteredModules = useMemo(() => {
    const term = query.trim().toLowerCase()
    return modules.map((module) => ({
      ...module,
      visibleTopics: module.topics.filter((topic) => !term || topic.title.toLowerCase().includes(term)),
    })).filter((module) => module.visibleTopics.length)
  }, [modules, query])
  const progressPercentage = Math.min(100, Math.max(0, Number(overallProgress.percentage) || 0))

  return (
    <aside className={`learning-sidebar ${open ? 'learning-sidebar-open' : ''}`} aria-label={`${courseTitle} curriculum`}>
      <div className="learning-sidebar-head">
        <button type="button" className="icon-button learning-sidebar-close" aria-label="Close course menu" onClick={onClose}><X size={18} /></button>
        <Link className="back-courses" to="/courses"><ArrowLeft size={14} /> All courses</Link>
        <span className="sidebar-kicker"><BookOpen size={14} /> COURSE CONTENTS</span>
        <h2>{courseTitle}</h2>
        <div className="learning-progress">
          <div><span>Course progress</span><strong>{progressPercentage}%</strong></div>
          <div
            className="progress-track"
            role="progressbar"
            aria-label="Course progress"
            aria-valuenow={progressPercentage}
            aria-valuemin="0"
            aria-valuemax="100"
          >
            <span style={{ width: `${progressPercentage}%` }} />
          </div>
          <small>{overallProgress.completed} of {overallProgress.total} topics completed</small>
          {progressError && <p className="demo-progress-error" role="alert">{progressError}</p>}
        </div>
      </div>
      <label className="lesson-search">
        <Search size={15} aria-hidden="true" />
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search lessons" aria-label="Search lessons" />
      </label>
      <nav className="module-list" aria-label="Course modules">
        {filteredModules.length ? filteredModules.map((module, moduleIndex) => {
          const expanded = expandedModuleSlugs.has(module.slug)
          const completedCount = module.topics.filter((topic) => completedTopics.has(topic.slug)).length
          const topicsId = `module-topics-${module.slug}`
          return (
            <section className="curriculum-module" key={module.slug}>
              <button
                type="button"
                className="module-heading"
                aria-expanded={expanded}
                aria-controls={topicsId}
                onClick={() => onToggleModule(module.slug)}
              >
                <span className="module-heading-copy">
                  <span className="module-index">{String(moduleIndex + 1).padStart(2, '0')}</span>
                  <span className="module-heading-text">
                    <strong>{module.title}</strong>
                    <small>{completedCount}/{module.topics.length} lessons complete</small>
                  </span>
                </span>
                {expanded ? <ChevronDown size={17} aria-hidden="true" /> : <ChevronRight size={17} aria-hidden="true" />}
              </button>
              {expanded && <div className="lesson-list" id={topicsId}>
                {module.visibleTopics.map((topic) => {
                  const selected = topic.slug === activeTopicSlug
                  const status = topicStatuses[topic.slug] || 'LOCKED'
                  const locked = status === 'LOCKED'
                  const requiredTopic = requiredTopics[topic.slug]
                  const accessibleName = locked && requiredTopic
                    ? `${topic.title} — locked; complete the required assessment for ${requiredTopic.title}`
                    : `${topic.title} — ${status.replaceAll('_', ' ').toLowerCase()}`
                  return (
                    <button
                      type="button"
                      key={topic.slug}
                      className={`lesson-nav-item ${selected ? 'selected' : ''}`}
                      aria-label={accessibleName}
                      title={locked && requiredTopic ? `Complete ${requiredTopic.title} to unlock this topic` : undefined}
                      aria-current={selected ? 'page' : undefined}
                      disabled={locked}
                      onClick={() => onSelectTopic(topic.slug)}
                    >
                      <TopicProgressIndicator status={status} compact />
                      <span className="lesson-nav-title">{topic.title}</span>
                    </button>
                  )
                })}
              </div>}
            </section>
          )
        }) : <p className="topic-search-empty">No lessons match your search.</p>}
      </nav>
    </aside>
  )
}
