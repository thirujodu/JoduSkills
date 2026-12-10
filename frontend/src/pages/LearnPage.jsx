import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ArrowLeft, BookOpen, Bookmark, BookmarkCheck, ChevronLeft, ChevronRight, Menu } from 'lucide-react'
import { assessmentService, courseService, learningService } from '../services/api'
import CourseSidebar from '../components/learning/CourseSidebar'
import LearningTabs from '../components/learning/LearningTabs'
import TopicAccessGuard from '../components/learning/TopicAccessGuard'
import NotFoundPage from './NotFoundPage'

const CodeBlock = lazy(() => import('../components/learning/CodeBlock'))
const TOPIC_LOAD_TIMEOUT_MS = 15000

function ContentRenderer({ blocks }) {
  if (!blocks?.length) return <p>No lesson content has been published for this topic.</p>
  return (
    <div className="topic-tab-content">
      {blocks.map((block) => {
        const structured = block.structured_data || {}
        const listItems = Array.isArray(structured.items)
          ? structured.items
          : (block.body || '').split(/\r?\n/).filter(Boolean)
        const tableRows = Array.isArray(structured.rows) ? structured.rows : []
        return (
          <section className="topic-section" id={`block-${block.id}`} key={block.id}>
            {block.heading && <h2>{block.heading}</h2>}
            {block.body && !['BULLET_LIST', 'NUMBERED_LIST', 'TABLE', 'IMAGE'].includes(block.block_type) && <p>{block.body}</p>}
            {block.image_url && <img src={block.image_url} alt={block.image_alt_text || ''} />}
            {block.block_type === 'BULLET_LIST' && listItems.length > 0 && <ul>{listItems.map((item, index) => <li key={index}>{String(item)}</li>)}</ul>}
            {block.block_type === 'NUMBERED_LIST' && listItems.length > 0 && <ol>{listItems.map((item, index) => <li key={index}>{String(item)}</li>)}</ol>}
            {block.block_type === 'TABLE' && Array.isArray(structured.headers) && (
              <div className="table-responsive"><table><thead><tr>{structured.headers.map((header, index) => <th key={index}>{String(header)}</th>)}</tr></thead><tbody>{tableRows.map((row, rowIndex) => <tr key={rowIndex}>{(Array.isArray(row) ? row : []).map((cell, cellIndex) => <td key={cellIndex}>{String(cell ?? '')}</td>)}</tr>)}</tbody></table></div>
            )}
            {block.source_code && <Suspense fallback={<div className="code-example-loading">Loading code…</div>}><CodeBlock code={block.source_code} label={`${block.programming_language || 'code'}.${block.programming_language === 'Python' ? 'py' : 'txt'}`} /></Suspense>}
            {block.expected_output && <div className="output-box"><span>OUTPUT</span><code>{block.expected_output}</code></div>}
          </section>
        )
      })}
    </div>
  )
}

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
  const [downloadingMaterialId, setDownloadingMaterialId] = useState(null)
  const [loadedCourseRoute, setLoadedCourseRoute] = useState('')
  const [loadedTopicId, setLoadedTopicId] = useState(null)
  const [error, setError] = useState('')
  const [locked, setLocked] = useState(null)
  const [showSidebar, setShowSidebar] = useState(false)
  const [expandedModulesByCourse, setExpandedModulesByCourse] = useState({})
  const requestedTopicId = searchParams.get('topic')
  const expandedModuleSlugs = useMemo(
    () => new Set(expandedModulesByCourse[slug] || []),
    [expandedModulesByCourse, slug],
  )

  const expandModuleContaining = useCallback((topicId, courseModules) => {
    const module = courseModules.find((item) => item.topics?.some(
      (topic) => String(topic.topic_id || topic.id) === String(topicId),
    ))
    if (!module) return
    setExpandedModulesByCourse((current) => ({
      ...current,
      [slug]: [...new Set([...(current[slug] || []), module.slug])],
    }))
  }, [slug])

  function toggleModule(moduleSlug) {
    setExpandedModulesByCourse((current) => {
      const expanded = new Set(current[slug] || [])
      if (expanded.has(moduleSlug)) expanded.delete(moduleSlug)
      else expanded.add(moduleSlug)
      return { ...current, [slug]: [...expanded] }
    })
  }

  const modules = useMemo(() => (curriculum?.modules || []).map((module) => ({
    slug: module.slug,
    title: module.title,
    topics: (module.topics || []).map((topic) => ({
      slug: String(topic.topic_id || topic.id),
      title: topic.title,
      duration: `${topic.estimated_read_time || 0} min`,
    })),
  })), [curriculum])
  const orderedTopics = useMemo(() => modules.flatMap((module) => module.topics), [modules])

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
        const allTopics = curriculumData.modules.flatMap((module) => module.topics || [])
        const selected = requestedTopicId
          ? allTopics.find((topic) => String(topic.topic_id || topic.id) === String(requestedTopicId))
          : allTopics.find((topic) => topic.is_accessible) || allTopics[0]
        if (requestedTopicId && !selected) {
          setError('This topic is not available in this course.')
          return
        }
        setActiveTopic(selected || null)
        if (selected) expandModuleContaining(selected.topic_id || selected.id, curriculumData.modules)
      })
      .catch((requestError) => active && setError(requestError.status === 403 ? 'Enrollment is required to open this course.' : requestError.status === 404 ? 'This course could not be found.' : requestError.message))
      .finally(() => active && setLoadedCourseRoute(routeKey))
    return () => { active = false }
  }, [slug, requestedTopicId, expandModuleContaining])

  useEffect(() => {
    if (!activeTopic) return
    let active = true
    let timeoutId
    const topicId = activeTopic.topic_id || activeTopic.id
    async function loadTopic() {
      try {
        const topicData = (async () => {
          await learningService.startTopic(topicId)
          return Promise.all([
            learningService.topic(topicId),
            learningService.content(topicId),
            learningService.examples(topicId),
            learningService.interviews(topicId),
            learningService.exercises(topicId),
            learningService.materials(topicId),
            learningService.assessments(topicId),
            learningService.bookmarks(),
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
        setBookmarked(Array.isArray(bookmarkData) && bookmarkData.some((item) => item.topic_id === topicId))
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
  }, [activeTopic])

  function selectTopic(topicSlug) {
    const selectedTopic = curriculum?.modules?.flatMap((module) => module.topics || []).find(
      (topic) => String(topic.topic_id || topic.id) === String(topicSlug),
    )
    if (!selectedTopic?.is_accessible) return
    expandModuleContaining(selectedTopic.topic_id || selectedTopic.id, curriculum?.modules || [])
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
      const attemptData = await assessmentService.start(assessment.id)
      setAttempt(attemptData)
      setAnswers({})
      setQuestionIndex(0)
      setResult(null)
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  async function submitAssessment() {
    if (!attempt) return
    const questions = attempt.questions || []
    if (questions.some((question) => !answers[question.question_id])) {
      setError('Answer every required question before submitting.')
      return
    }
    try {
      const submitted = await assessmentService.submit(attempt.id, questions.map((question) => ({
        question_id: question.question_id,
        selected_option_id: answers[question.question_id],
      })))
      setResult(submitted)
      setError('')
      const data = await courseService.curriculum(slug)
      setCurriculum(data)
      expandModuleContaining(activeTopic.topic_id || activeTopic.id, data.modules)
    } catch (requestError) {
      setError(requestError.data?.detail || requestError.message)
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
    const state = curriculum?.modules?.flatMap((module) => module.topics || []).find((item) => String(item.topic_id || item.id) === topic.slug)
    return state?.status === 'COMPLETED' ? 'COMPLETED' : state?.is_accessible ? 'AVAILABLE' : 'LOCKED'
  }
  const overallProgress = curriculum?.course_progress || { completed: 0, total: orderedTopics.length, percentage: 0 }
  const activeIndex = orderedTopics.findIndex((topic) => topic.slug === String(activeTopic.topic_id || activeTopic.id))
  const activeModule = modules.find((module) => module.topics.some((topic) => topic.slug === String(activeTopic.topic_id || activeTopic.id)))

  return (
    <div className="learning-layout">
      <CourseSidebar
        courseTitle={course.title}
        modules={modules}
        activeTopicSlug={String(activeTopic.topic_id || activeTopic.id)}
        expandedModuleSlugs={expandedModuleSlugs}
        topicStatuses={topicStatuses}
        requiredTopics={Object.fromEntries(orderedTopics.map((topic) => [topic.slug, null]))}
        overallProgress={{ completed: overallProgress.completed, total: overallProgress.total, percentage: overallProgress.percentage }}
        completedTopicSlugs={orderedTopics.filter((topic) => topicStatuses[topic.slug] === 'COMPLETED').map((topic) => topic.slug)}
        onToggleModule={toggleModule}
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
          <div className="learning-top-actions">
            <button type="button" className={`icon-button ${bookmarked ? 'bookmarked' : ''}`} aria-label={bookmarked ? 'Remove bookmark' : 'Bookmark topic'} onClick={toggleBookmark}>{bookmarked ? <BookmarkCheck size={18} /> : <Bookmark size={18} />}</button>
          </div>
        </header>
        <article className="lesson-content">
          <div className="lesson-label"><span>{activeModule?.title?.toUpperCase()}</span><i />{activeTopic.estimated_read_time || activeTopic.estimated_read_time_minutes || 0} min</div>
          <h1>{topicDetail?.title || activeTopic.title}</h1>
          <LearningTabs activeTab={activeTab} onChange={setActiveTab} />
          <div className="topic-panel" role="region">
            {activeTab === 'lesson' && <ContentRenderer blocks={blocks} />}
            {activeTab === 'examples' && <div className="topic-tab-content">{examples.length ? examples.map((item) => <section className="topic-section" key={item.id}><h2>{item.title}</h2><p>{item.description}</p><Suspense fallback={<div>Loading code…</div>}><CodeBlock code={item.source_code} label={`${item.programming_language}.${item.programming_language === 'Python' ? 'py' : 'txt'}`} /></Suspense><div className="output-box"><span>OUTPUT</span><code>{item.expected_output}</code></div></section>) : <p>No published code examples for this topic.</p>}</div>}
            {activeTab === 'interview' && <div className="topic-tab-content">{interviews.length ? interviews.map((item) => <section className="topic-section" key={item.id}><h2>{item.question}</h2><p><strong>Answer:</strong> {item.short_answer}</p>{item.detailed_answer && <p>{item.detailed_answer}</p>}{item.code_example && <pre className="assessment-code"><code>{item.code_example}</code></pre>}{item.expected_output && <div className="output-box"><span>OUTPUT</span><code>{item.expected_output}</code></div>}</section>) : <p>No published interview questions for this topic.</p>}</div>}
            {activeTab === 'exercises' && <div className="topic-tab-content">{exercises.length ? exercises.map((item) => <section className="topic-section" key={item.id}><h2>{item.title}</h2><p>{item.problem_statement}</p><ul>{item.requirements?.map((value) => <li key={value}>{value}</li>)}</ul></section>) : <p>No published practice exercises for this topic.</p>}</div>}
            {activeTab === 'materials' && <div className="topic-tab-content">{materials.length ? materials.map((item) => <section className="topic-section" key={item.id}><h2>{item.title}</h2><p>{item.description}</p>{item.external_url ? <a className="button button-outline" href={item.external_url} target="_blank" rel="noreferrer">Open resource</a> : item.download_url ? <button type="button" className="button button-outline" onClick={() => downloadMaterial(item)} disabled={downloadingMaterialId === item.id}>{downloadingMaterialId === item.id ? 'Downloading…' : 'Download'}</button> : null}</section>) : <p>No published study materials for this topic.</p>}</div>}
            {activeTab === 'quiz' && <section className="assessment-card topic-section">
              {assessments.map((assessment) => <div key={assessment.id}><h2>{assessment.title}</h2><p>{assessment.description}</p><p><strong>Passing score:</strong> {assessment.passing_percentage}%</p><button type="button" className="button button-primary" onClick={() => startAssessment(assessment)} disabled={Boolean(attempt)}>Start assessment</button></div>)}
              {!assessments.length && <p>No published assessments for this topic.</p>}
              {attempt && !result && <div className="assessment-question"><span className="eyebrow">QUESTION {(questionIndex + 1)} OF {attempt.questions.length}</span><h3>{attempt.questions[questionIndex]?.question_text}</h3><fieldset>{attempt.questions[questionIndex]?.options.map((option) => <label className="quiz-option" key={option.option_id}><input type="radio" name={`q-${attempt.questions[questionIndex].question_id}`} checked={answers[attempt.questions[questionIndex].question_id] === option.option_id} onChange={() => setAnswers((current) => ({ ...current, [attempt.questions[questionIndex].question_id]: option.option_id }))} /><span>{option.option_text}</span></label>)}</fieldset><div className="assessment-question-actions"><button type="button" className="button button-outline" disabled={questionIndex === 0} onClick={() => setQuestionIndex((value) => value - 1)}>Previous</button>{questionIndex < attempt.questions.length - 1 ? <button type="button" className="button button-primary" onClick={() => setQuestionIndex((value) => value + 1)}>Next question</button> : <button type="button" className="button button-primary" onClick={submitAssessment}>Submit assessment</button>}</div></div>}
              {result && <div className="assessment-result"><h2>{result.is_passed ? 'Assessment passed' : 'Retry required'}</h2><p>{result.correct_answers} correct · {result.percentage}% · Passing: {result.passing_percentage}%</p>{result.topic_completed && <p>Topic completed and progress refreshed.</p>}</div>}
              {error && <p className="field-error" role="alert">{error}</p>}
            </section>}
          </div>
          <div className="lesson-navigation">
            <button type="button" className="button button-outline" disabled={activeIndex <= 0} onClick={() => selectTopic(orderedTopics[activeIndex - 1].slug)}><ChevronLeft size={16} /> Previous lesson</button>
            <button type="button" className="button button-primary" disabled={!activeTopic.next_topic} onClick={() => activeTopic.next_topic && selectTopic(String(activeTopic.next_topic.topic_id || activeTopic.next_topic.id))}><span>Next lesson</span><ChevronRight size={16} /></button>
          </div>
        </article>
      </main>
    </div>
  )
}
