import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, BookOpen, Search, Trophy, X } from 'lucide-react'
import TopicProgressIndicator from './TopicProgressIndicator'

export default function CourseSidebar({
  courseTitle,
  courseDescription,
  topics,
  activeTopicSlug,
  topicStatuses,
  requiredTopics,
  overallProgress,
  onSelectTopic,
  progressError,
  guestMode = false,
  guestPracticeCount = 0,
  onClose,
  open,
}) {
  const [query, setQuery] = useState('')
  const visibleTopics = useMemo(() => {
    const term = query.trim().toLowerCase()
    return topics.filter((topic) => !term || topic.title.toLowerCase().includes(term))
  }, [topics, query])
  const progressPercentage = Math.min(100, Math.max(0, Number(overallProgress.percentage) || 0))

  return (
    <aside className={`learning-sidebar ${open ? 'learning-sidebar-open' : ''}`} aria-label={`${courseTitle} curriculum`}>
      <div className="learning-sidebar-head">
        <button type="button" className="icon-button learning-sidebar-close" aria-label="Close course menu" onClick={onClose}><X size={18} /></button>
        <Link className="back-courses" to="/courses"><ArrowLeft size={14} /> All courses</Link>
        <section className="course-info-card">
          <div className="course-info-icon"><BookOpen size={22} /></div>
          <span>COURSE CONTENTS</span>
          <h2>{courseTitle}</h2>
          <p>{courseDescription || 'Learn practical skills through clear lessons and guided practice.'}</p>
        </section>
        <section className="learning-progress-card">
          <div className="progress-card-icon"><Trophy size={20} /></div>
          <div className="progress-card-copy"><span>{guestMode ? 'Guest practice' : 'Course progress'}</span><strong>{progressPercentage}%</strong></div>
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
          <small>{guestMode
            ? `${guestPracticeCount} practice ${guestPracticeCount === 1 ? 'result' : 'results'} saved on this device.`
            : `${overallProgress.completed} of ${overallProgress.total} topics completed`}</small>
          {progressError && <p className="demo-progress-error" role="alert">{progressError}</p>}
        </section>
      </div>
      <label className="lesson-search">
        <Search size={15} aria-hidden="true" />
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search lessons" aria-label="Search lessons" />
      </label>
      <nav className="flat-topic-list" aria-label="Course topics">
        {visibleTopics.length
          ? visibleTopics.map((topic) => {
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
          })
          : <p className="topic-search-empty">No lessons match your search.</p>}
      </nav>
    </aside>
  )
}
