import { useEffect, useMemo, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ArrowLeft, BookOpen, ChevronLeft, ChevronRight, Menu } from 'lucide-react'
import { assessmentService, courseService, learningService } from '../services/api'
import CourseSidebar from '../components/learning/CourseSidebar'
import LearningTabs from '../components/learning/LearningTabs'
import LessonHero from '../components/learning/LessonHero'
import LessonContent from '../components/learning/LessonContent'
import CodeExamplesPanel from '../components/learning/CodeExamplesPanel'
import InterviewPanel from '../components/learning/InterviewPanel'
import PracticeExercisesPanel from '../components/learning/PracticeExercisesPanel'
import MaterialsPanel from '../components/learning/MaterialsPanel'
import AssessmentPanel from '../components/learning/AssessmentPanel'
import TopicAccessGuard from '../components/learning/TopicAccessGuard'
import NotFoundPage from './NotFoundPage'
import {
  getGuestBookmarks,
  getGuestPracticeCompletions,
  recordGuestPracticeCompletion,
  recordGuestTopicView,
  toggleGuestBookmark,
} from '../utils/guestLearningStorage'
import '../styles/learning-premium.css'

const TOPIC_LOAD_TIMEOUT_MS = 15000

export default function LearnPage() {
  const { slug } = useParams()
  const [searchParams, setSearchParams] = useSearchParams()
  const [course, setCourse] = useState(null)
  const [curriculum, setCurriculum] = useState(null)
  const [activeTopic, setActiveTopic] = useState(null)
  const [topicDetail, setTopicDetail] = useState(null)
  const [blocks, setBlocks] = useState([])
  const [examples, setExamples] = useState([])
  const [interviews, setInterviews] = useState([])
  const [exercises, setExercises] = useState([])
  const [materials, setMaterials] = useState([])
  const [assessments, setAssessments] = useState([])
  const [attempt, setAttempt] = useState(null)
  const [answers, setAnswers] = useState({})
  const [result, setResult] = useState(null)
  const [questionIndex, setQuestionIndex] = useState(0)
  const [activeTab, setActiveTab] = useState('lesson')
  const [bookmarked, setBookmarked] = useState(false)
  const [guestPracticeCount, setGuestPracticeCount] = useState(() => getGuestPracticeCompletions().length)
  const [downloadingMaterialId, setDownloadingMaterialId] = useState(null)
  const [loadedCourseRoute, setLoadedCourseRoute] = useState('')
  const [loadedTopicId, setLoadedTopicId] = useState(null)
  const [error, setError] = useState('')
  const [locked, setLocked] = useState(null)
  const [showSidebar, setShowSidebar] = useState(false)
  const requestedTopicId = searchParams.get('topic')
  const hasEnrolledAccess = curriculum?.enrolled === true
  const guestPracticeMode = !hasEnrolledAccess
  const orderedTopics = useMemo(() => {
    const topics = Array.isArray(curriculum?.topics)
      ? curriculum.topics
      : (curriculum?.modules || []).flatMap((module) => module.topics || [])
    return topics.map((topic) => ({
      ...topic,
      slug: String(topic.topic_id || topic.id),
      duration: `${topic.estimated_read_time || topic.estimated_read_time_minutes || 0} min`,
    })).sort((left, right) => Number(left.display_order || 0) - Number(right.display_order || 0)
      || Number(left.topic_id || left.id) - Number(right.topic_id || right.id))
  }, [curriculum])
  const availableTabIds = useMemo(() => [
    'lesson',
    ...(examples.length ? ['examples'] : []),
    ...(interviews.length ? ['interview'] : []),
    ...(exercises.length ? ['exercises'] : []),
    ...(materials.length ? ['materials'] : []),
    ...(assessments.length ? ['quiz'] : []),
  ], [assessments.length, examples.length, exercises.length, interviews.length, materials.length])
  const visibleActiveTab = availableTabIds.includes(activeTab) ? activeTab : 'lesson'

  useEffect(() => {
    let active = true
    const routeKey = `${slug}:${requestedTopicId || ''}`
    Promise.all([courseService.get(slug), courseService.curriculum(slug)])
      .then(([courseData, curriculumData]) => {
        if (!active) return
        setError('')
        setLocked(null)
        setCourse(courseData)
        setCurriculum(curriculumData)
        const allTopics = Array.isArray(curriculumData.topics)
          ? curriculumData.topics
          : (curriculumData.modules || []).flatMap((module) => module.topics || [])
        const selected = requestedTopicId
          ? allTopics.find((topic) => String(topic.topic_id || topic.id) === String(requestedTopicId))
          : allTopics.find((topic) => topic.is_accessible) || allTopics[0]
        if (requestedTopicId && !selected) {
          setError('This topic is not available in this course.')
          return
        }
        setActiveTopic(selected || null)
      })
      .catch((requestError) => active && setError(requestError.status === 403 ? 'Enrollment is required to open this course.' : requestError.status === 404 ? 'This course could not be found.' : requestError.message))
      .finally(() => active && setLoadedCourseRoute(routeKey))
    return () => { active = false }
  }, [slug, requestedTopicId])

  useEffect(() => {
    if (!activeTopic) return
    let active = true
    let timeoutId
    const topicId = activeTopic.topic_id || activeTopic.id
    async function loadTopic() {
      try {
        const topicData = (async () => {
          if (hasEnrolledAccess) await learningService.startTopic(topicId)
          return Promise.all([
            learningService.topic(topicId),
            learningService.content(topicId),
            learningService.examples(topicId),
            learningService.interviews(topicId),
            learningService.exercises(topicId),
            learningService.materials(topicId),
            learningService.assessments(topicId),
            hasEnrolledAccess ? learningService.bookmarks() : Promise.resolve([]),
          ])
        })()
        const [detail, content, code, interviewsData, exerciseData, materialData, assessmentData, bookmarkData] = await Promise.race([
          topicData,
          new Promise((_, reject) => {
            timeoutId = window.setTimeout(
              () => reject(new Error('Lesson content is taking too long to load. Check your connection and refresh the page to try again.')),
              TOPIC_LOAD_TIMEOUT_MS,
            )
          }),
        ])
        if (!active) return
        setTopicDetail(detail)
        setBlocks(content)
        setExamples(code)
        setInterviews(interviewsData)
        setExercises(exerciseData)
        setMaterials(materialData)
        setAssessments(assessmentData)
        setBookmarked(hasEnrolledAccess
          ? Array.isArray(bookmarkData) && bookmarkData.some((item) => item.topic_id === topicId)
          : getGuestBookmarks().includes(String(topicId)))
        if (!hasEnrolledAccess) {
          recordGuestTopicView({
            courseSlug: slug,
            topicId,
            title: detail.title,
          })
        }
        setLoadedTopicId(String(topicId))
      } catch (requestError) {
        if (!active) return
        if (requestError.status === 403) {
          setLocked({ topicId: String(topicId), data: requestError.data })
        } else {
          setError(requestError.message)
        }
      } finally {
        window.clearTimeout(timeoutId)
      }
    }
    loadTopic()
    return () => {
      active = false
      window.clearTimeout(timeoutId)
    }
  }, [activeTopic, hasEnrolledAccess, slug])

  function selectTopic(topicSlug) {
    const selectedTopic = orderedTopics.find((topic) => topic.slug === String(topicSlug))
    if (!selectedTopic) return
    if (hasEnrolledAccess && !selectedTopic?.is_accessible) return
    setLoadedTopicId(null)
    setError('')
    setLocked(null)
    setTopicDetail(null)
    setBlocks([])
    setExamples([])
    setInterviews([])
    setExercises([])
    setMaterials([])
    setAssessments([])
    setAttempt(null)
    setAnswers({})
    setResult(null)
    setBookmarked(false)
    setQuestionIndex(0)
    setSearchParams({ topic: topicSlug }, { replace: false })
    setShowSidebar(false)
  }

  async function toggleBookmark() {
    const topicId = activeTopic?.topic_id || activeTopic?.id
    if (!topicId) return
    try {
      if (!hasEnrolledAccess) {
        setBookmarked(toggleGuestBookmark(topicId))
        return
      }
      if (bookmarked) {
        const bookmarks = await learningService.bookmarks()
        const bookmark = bookmarks.find((item) => item.topic_id === topicId)
        if (bookmark) await learningService.removeBookmark(bookmark.id)
      } else {
        await learningService.addBookmark(topicId)
      }
      setBookmarked((current) => !current)
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  async function downloadMaterial(material) {
    setDownloadingMaterialId(material.id)
    try {
      const { blob, filename } = await learningService.downloadMaterial(material.id)
      const objectUrl = URL.createObjectURL(blob)
      const anchor = document.createElement('a')
      anchor.href = objectUrl
      anchor.download = filename || material.title.replace(/[<>:"/\\|?*]/g, '_')
      document.body.append(anchor)
      anchor.click()
      anchor.remove()
      window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setDownloadingMaterialId(null)
    }
  }

  async function startAssessment(assessment) {
    try {
      const attemptData = guestPracticeMode
        ? await assessmentService.guestStart(assessment.id)
        : await assessmentService.start(assessment.id)
      setAttempt(attemptData)
      setAnswers({})
      setQuestionIndex(0)
      setResult(null)
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  function answerAssessmentQuestion(questionId, optionId) {
    setAnswers((current) => ({ ...current, [questionId]: optionId }))
  }

  function retryAssessment() {
    setAttempt(null)
    setAnswers({})
    setQuestionIndex(0)
    setResult(null)
    setError('')
  }

  async function submitAssessment() {
    if (!attempt) return
    const questions = attempt.questions || []
    if (questions.some((question) => !answers[question.question_id])) {
      setError('Answer every required question before submitting.')
      return
    }
    try {
      const answerPayload = questions.map((question) => ({
        question_id: question.question_id,
        selected_option_id: answers[question.question_id],
      }))
      const submitted = guestPracticeMode
        ? await assessmentService.guestSubmit(attempt.token, answerPayload)
        : await assessmentService.submit(attempt.id, answerPayload)
      setResult(submitted)
      setError('')
      if (guestPracticeMode) {
        recordGuestPracticeCompletion({
          assessmentId: assessmentIdForAttempt(),
          topicId: activeTopic.topic_id || activeTopic.id,
          isPassed: submitted.is_passed,
          percentage: submitted.percentage,
        })
        setGuestPracticeCount(getGuestPracticeCompletions().length)
      } else {
        const data = await courseService.curriculum(slug)
        setCurriculum(data)
      }
    } catch (requestError) {
      setError(requestError.data?.detail || requestError.message)
    }

    function assessmentIdForAttempt() {
      return assessments.find((assessment) => assessment.title === attempt?.assessment_title)?.id || ''
    }
  }

  const routeKey = `${slug}:${requestedTopicId || ''}`
  const activeTopicId = activeTopic ? String(activeTopic.topic_id || activeTopic.id) : null
  const activeLock = locked?.topicId === activeTopicId ? locked.data : null
  if (loadedCourseRoute !== routeKey) return <div className="route-loading" role="status">Loading course…</div>
  if (error && !activeLock) return <div className="empty-state"><h2>Unable to load this lesson</h2><p>{error}</p><Link className="button button-outline" to={`/courses/${slug}`}>Return to course</Link></div>
  if (!course) return <NotFoundPage />

  if (activeLock) return <TopicAccessGuard topicTitle={activeLock.prerequisite_topic?.title || 'this topic'} requiredTopic={activeLock.prerequisite_topic} courseSlug={slug} onSelectRequiredTopic={() => { if (activeLock.prerequisite_topic) selectTopic(String(activeLock.prerequisite_topic.id)) }} />

  if (!activeTopic) return <div className="learning-unavailable"><BookOpen size={24} /><h1>{course.title}</h1><p>This course has no published topics yet.</p><Link className="button button-outline" to="/courses"><ArrowLeft size={16} /> Browse courses</Link></div>
  if (loadedTopicId !== activeTopicId) return <div className="route-loading" role="status">Loading topic…</div>

  const topicStatuses = Object.fromEntries(orderedTopics.map((topic) => [topic.slug, topicStatusesFor(topic)]))
  function topicStatusesFor(topic) {
    if (!hasEnrolledAccess) return 'AVAILABLE'
    const state = orderedTopics.find((item) => String(item.topic_id || item.id) === topic.slug)
    return state?.status === 'COMPLETED' ? 'COMPLETED' : state?.is_accessible ? 'AVAILABLE' : 'LOCKED'
  }
  const overallProgress = curriculum?.course_progress || { completed: 0, total: orderedTopics.length, percentage: 0 }
  const activeIndex = orderedTopics.findIndex((topic) => topic.slug === String(activeTopic.topic_id || activeTopic.id))
  const nextTopic = orderedTopics[activeIndex + 1] || null
  const lessonIntroduction = blocks.find((block) => (block.heading || '').toLowerCase().includes('introduction'))?.body
    || topicDetail?.introduction
    || activeTopic.introduction

  return (
    <div className="learning-layout">
      <CourseSidebar
        courseTitle={course.title}
        courseDescription={course.short_description}
        topics={orderedTopics}
        activeTopicSlug={String(activeTopic.topic_id || activeTopic.id)}
        topicStatuses={topicStatuses}
        requiredTopics={Object.fromEntries(orderedTopics.map((topic) => [topic.slug, null]))}
        overallProgress={{ completed: overallProgress.completed, total: overallProgress.total, percentage: overallProgress.percentage }}
        guestMode={!hasEnrolledAccess}
        guestPracticeCount={guestPracticeCount}
        onSelectTopic={selectTopic}
        onClose={() => setShowSidebar(false)}
        open={showSidebar}
        progressError=""
      />
      {showSidebar && <button className="sidebar-scrim learning-scrim" aria-label="Close learning navigation" onClick={() => setShowSidebar(false)} />}
      <main className="learning-main-column">
        <header className="learning-topbar">
          <button type="button" className="icon-button lesson-menu-trigger" aria-label="Open course curriculum" onClick={() => setShowSidebar(true)}><Menu size={19} /></button>
          <div className="learning-crumb"><Link to="/courses">Courses</Link><span>/</span><span>{course.title}</span></div>
          <span className="learning-mode-label">{guestPracticeMode ? 'Guest learning' : 'Verified progress'}</span>
        </header>
        <article className="lesson-content">
          <LessonHero
            courseTitle={course.title}
            courseSlug={course.slug}
            lessonTitle={topicDetail?.title || activeTopic.title}
            duration={activeTopic.estimated_read_time || activeTopic.estimated_read_time_minutes || 0}
            introduction={lessonIntroduction}
            bookmarked={bookmarked}
            onToggleBookmark={toggleBookmark}
          />
          <LearningTabs activeTab={visibleActiveTab} onChange={setActiveTab} availableTabIds={availableTabIds} />
          <div className="topic-panel" role="tabpanel" id={`panel-${visibleActiveTab}`}>
            {visibleActiveTab === 'lesson' && <LessonContent blocks={blocks} />}
            {visibleActiveTab === 'examples' && <CodeExamplesPanel examples={examples} />}
            {visibleActiveTab === 'interview' && <InterviewPanel questions={interviews} />}
            {visibleActiveTab === 'exercises' && <PracticeExercisesPanel exercises={exercises} />}
            {visibleActiveTab === 'materials' && <MaterialsPanel materials={materials} downloadingId={downloadingMaterialId} onDownload={downloadMaterial} />}
            {visibleActiveTab === 'quiz' && <AssessmentPanel assessments={assessments} attempt={attempt} answers={answers} questionIndex={questionIndex} result={result} guestMode={guestPracticeMode} error={error} onStart={startAssessment} onAnswer={answerAssessmentQuestion} onQuestionChange={setQuestionIndex} onSubmit={submitAssessment} onRetry={retryAssessment} />}
          </div>
          <div className="lesson-navigation">
            <button type="button" className="button button-outline" disabled={activeIndex <= 0} onClick={() => selectTopic(orderedTopics[activeIndex - 1].slug)}><ChevronLeft size={16} /> Previous lesson</button>
            <button type="button" className="button button-primary" disabled={!nextTopic} onClick={() => nextTopic && selectTopic(String(nextTopic.topic_id || nextTopic.id))}><span>Next lesson</span><ChevronRight size={16} /></button>
          </div>
        </article>
      </main>
    </div>
  )
}
