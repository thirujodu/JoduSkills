import { Bookmark, BookmarkCheck, Clock3, Layers3 } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function LessonHero({
  courseTitle,
  courseSlug,
  lessonTitle,
  duration,
  introduction,
  bookmarked,
  onToggleBookmark,
}) {
  return (
    <header className="lesson-hero">
      <div className="lesson-hero-copy">
        <nav className="lesson-breadcrumbs" aria-label="Lesson breadcrumbs">
          <Link to="/courses">Courses</Link>
          <span>/</span>
          <Link to={`/courses/${courseSlug}`}>{courseTitle}</Link>
          <span>/</span>
          <span>{lessonTitle}</span>
        </nav>
        <div className="lesson-hero-kicker"><Layers3 size={15} /> TOPIC</div>
        <h1>{lessonTitle}</h1>
        {introduction && <p className="lesson-introduction">{introduction}</p>}
        <div className="lesson-hero-meta">
          <span><Clock3 size={16} /> {duration || 0} min lesson</span>
          <span><span className="lesson-meta-dot" /> Learn at your own pace</span>
        </div>
      </div>
      <div className="lesson-hero-visual" aria-hidden="true">
        <span className="lesson-orb lesson-orb-one" />
        <span className="lesson-orb lesson-orb-two" />
        <div className="lesson-illustration">
          <div className="lesson-laptop">
            <div className="lesson-laptop-toolbar"><i /><i /><i /></div>
            <div className="lesson-laptop-code"><span>&lt;</span><b>learn</b><span>/&gt;</span></div>
          </div>
          <div className="lesson-book lesson-book-one" />
          <div className="lesson-book lesson-book-two" />
          <div className="lesson-symbol lesson-symbol-one">{'{ }'}</div>
          <div className="lesson-symbol lesson-symbol-two">&lt;/&gt;</div>
        </div>
      </div>
      <button
        type="button"
        className={`lesson-hero-bookmark ${bookmarked ? 'active' : ''}`}
        aria-label={bookmarked ? 'Remove bookmark' : 'Bookmark lesson'}
        onClick={onToggleBookmark}
      >
        {bookmarked ? <BookmarkCheck size={19} /> : <Bookmark size={19} />}
        <span>{bookmarked ? 'Saved' : 'Save lesson'}</span>
      </button>
    </header>
  )
}
