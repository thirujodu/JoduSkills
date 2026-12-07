import { BookOpen, LockKeyhole } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function TopicAccessGuard({ topicTitle, requiredTopic, courseSlug, onSelectRequiredTopic }) {
  return (
    <section className="topic-access-guard" aria-labelledby="topic-locked-title">
      <div className="topic-access-icon"><LockKeyhole size={23} aria-hidden="true" /></div>
      <span className="eyebrow">SEQUENTIAL LEARNING</span>
      <h1 id="topic-locked-title">This topic is locked</h1>
      <p>
        “{topicTitle}” becomes available after you complete the required assessment for{' '}
        <strong>{requiredTopic?.title || 'the next required topic'}</strong>.
      </p>
      <div className="topic-access-actions">
        {requiredTopic && (
          <button type="button" className="button button-primary" onClick={onSelectRequiredTopic}>
            <BookOpen size={16} aria-hidden="true" /> Go to Required Topic
          </button>
        )}
        <Link className="button button-outline" to={`/courses/${courseSlug}`}>
          Return to Course
        </Link>
      </div>
    </section>
  )
}
