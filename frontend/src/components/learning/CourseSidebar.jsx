import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, BookOpen, ChevronDown, ChevronRight, Search, X } from 'lucide-react'
import { getModuleCompletion } from '../../services/learningProgressService'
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
  onResetDemoProgress,
  progressError,
  onClose,
  open,
}) {
  const [query, setQuery] = useState('')
  const filteredModules = useMemo(() => {
    const term = query.trim().toLowerCase()
    return modules.map((module) => ({
      ...module,
      visibleTopics: module.topics.filter((topic) => !term || topic.title.toLowerCase().includes(term)),
    })).filter((module) => module.visibleTopics.length)
  }, [modules, query])

  return (
    <aside className={`learning-sidebar ${open ? 'learning-sidebar-open' : ''}`} aria-label={`${courseTitle} curriculum`}>
      <div className="learning-sidebar-head">
        <button type="button" className="icon-button learning-sidebar-close" aria-label="Close course menu" onClick={onClose}><X size={18} /></button>
        <Link className="back-courses" to="/courses"><ArrowLeft size={14} /> All courses</Link>
        <span className="sidebar-kicker"><BookOpen size={14} /> COURSE CONTENTS</span>
        <h2>{courseTitle}</h2>
        <div className="learning-progress">
          <div><span>Course progress</span><strong>{overallProgress.percentage}%</strong></div>
          <div className="progress-track" role="progressbar" aria-label="Course progress" aria-valuenow={overallProgress.completed} aria-valuemin="0" aria-valuemax={overallProgress.total}>
            <span style={{ width: `${overallProgress.percentage}%` }} />
          </div>
          <small>{overallProgress.completed} of {overallProgress.total} topics completed</small>
          {import.meta.env.DEV && (
            <details className="demo-dev-controls">
              <summary>Development controls</summary>
              <button type="button" className="demo-progress-reset" onClick={onResetDemoProgress} disabled={!overallProgress.completed}>
                Reset demo progress
              </button>
            </details>
          )}
          {progressError && <p className="demo-progress-error" role="alert">{progressError}</p>}
        </div>
      </div>
      <label className="lesson-search">
        <Search size={15} aria-hidden="true" />
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search lessons" aria-label="Search lessons" />
      </label>
      <nav className="module-list" aria-label="Course modules">
        {filteredModules.length ? filteredModules.map((module, moduleIndex) => {
          const expanded = query.trim() !== '' || expandedModuleSlugs.has(module.slug)
          const completion = getModuleCompletion(module, completedTopicSlugs)
          return (
            <section className="curriculum-module" key={module.slug}>
              <button type="button" className="module-heading" aria-expanded={expanded} onClick={() => onToggleModule(module.slug)}>
                <span><span className="module-index">{String(moduleIndex + 1).padStart(2, '0')}</span><span><strong>{module.title}</strong><small>{completion.completed}/{completion.total} lessons complete</small></span></span>
                {expanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
              </button>
              {expanded && <div className="lesson-list">
                {module.visibleTopics.map((topic) => {
                  const selected = topic.slug === activeTopicSlug
                  const status = topicStatuses[topic.slug] || 'LOCKED'
                  const requiredTopic = requiredTopics[topic.slug]
                  const accessibleName = status === 'LOCKED' && requiredTopic
                    ? `${topic.title} — locked; complete the required assessment for ${requiredTopic.title}`
                    : `${topic.title} — ${status.replaceAll('_', ' ').toLowerCase()}`
                  return (
                    <button
                      type="button"
                      key={topic.slug}
                      className={`lesson-nav-item ${selected ? 'selected' : ''}`}
                      aria-label={accessibleName}
                      title={status === 'LOCKED' && requiredTopic ? `Complete ${requiredTopic.title} to unlock this topic` : undefined}
                      aria-current={selected ? 'page' : undefined}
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
