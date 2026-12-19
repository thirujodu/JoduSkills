import { useEffect, useMemo, useState } from 'react'
import { ArrowLeft, Eye, FileText } from 'lucide-react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { adminService } from '../services/api'
import LearningTabs from '../components/learning/LearningTabs'
import LessonContent from '../components/learning/LessonContent'
import CodeExamplesPanel from '../components/learning/CodeExamplesPanel'
import InterviewPanel from '../components/learning/InterviewPanel'
import PracticeExercisesPanel from '../components/learning/PracticeExercisesPanel'
import MaterialsPanel from '../components/learning/MaterialsPanel'
import '../styles/admin-preview.css'

function getOrderedPreviewTopics(data, requestedModuleId) {
  const modules = requestedModuleId
    ? data?.modules?.filter((module) => String(module.id) === requestedModuleId) || []
    : data?.modules || []
  const entries = modules.flatMap((module) => (module.topics || []).map((topic) => ({ topic, module })))
  const orderById = new Map((data?.topic_order || []).map((id, index) => [String(id), index]))

  entries.sort((left, right) => {
    const leftOrder = orderById.get(String(left.topic.id))
    const rightOrder = orderById.get(String(right.topic.id))
    if (leftOrder !== undefined || rightOrder !== undefined) {
      if (leftOrder === undefined) return 1
      if (rightOrder === undefined) return -1
      return leftOrder - rightOrder
    }

    const leftCourseOrder = Number(left.topic.course_display_order) || 0
    const rightCourseOrder = Number(right.topic.course_display_order) || 0
    if (leftCourseOrder && rightCourseOrder && leftCourseOrder !== rightCourseOrder) {
      return leftCourseOrder - rightCourseOrder
    }
    if (leftCourseOrder !== rightCourseOrder) return leftCourseOrder ? -1 : 1
    return Number(left.module.display_order || 0) - Number(right.module.display_order || 0)
      || left.module.id - right.module.id
      || Number(left.topic.display_order || 0) - Number(right.topic.display_order || 0)
      || left.topic.id - right.topic.id
  })

  return entries.map(({ topic }) => topic)
}

export default function AdminCoursePreviewPage() {
  const { courseId } = useParams()
  const [searchParams] = useSearchParams()
  const requestedModuleId = searchParams.get('moduleId')
  const requestedTopicId = searchParams.get('topicId')
  const [data, setData] = useState(null)
  const [topicId, setTopicId] = useState('')
  const [tab, setTab] = useState('lesson')
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    adminService.cms.previewCourse(courseId)
      .then((result) => {
        if (!active) return
        setData(result)
        const topics = getOrderedPreviewTopics(result, requestedModuleId)
        const requestedTopic = topics.find((topic) => String(topic.id) === requestedTopicId)
        if (requestedTopicId && !requestedTopic) {
          setTopicId('')
          setError('The requested topic is not available in this preview.')
          return
        }
        setError('')
        setTopicId(String(requestedTopic ? requestedTopic.id : topics[0]?.id || ''))
      })
      .catch((requestError) => active && setError(requestError.message))
    return () => { active = false }
  }, [courseId, requestedModuleId, requestedTopicId])

  const previewTopics = useMemo(
    () => getOrderedPreviewTopics(data, requestedModuleId),
    [data, requestedModuleId],
  )
  const topic = useMemo(() => previewTopics.find((item) => String(item.id) === topicId), [previewTopics, topicId])

  if (error) return <div className="admin-preview-page"><div className="admin-alert">{error}</div></div>
  if (!data) return <div className="route-loading">Loading draft preview…</div>

  return (
    <div className="admin-preview-page">
      <header className="admin-preview-header">
        <Link to={`/admin-dashboard/courses/${courseId}`}><ArrowLeft size={16} /> Back to Course Studio</Link>
        <div><span className="eyebrow"><Eye size={14} /> ADMIN DRAFT PREVIEW</span><h1>{data.course.title}</h1><p>{data.course.short_description}</p></div>
        <span className="admin-preview-badge">Unpublished preview</span>
      </header>
      <div className="admin-preview-layout">
        <aside>
          <h2>Curriculum</h2>
          <section aria-label="All topics">{previewTopics.map((item) => <button type="button" className={String(item.id) === topicId ? 'active' : ''} key={item.id} onClick={() => { setTopicId(String(item.id)); setTab('lesson') }}>{item.title}</button>)}</section>
        </aside>
        <main>
          {topic ? <>
            <div className="admin-preview-topic-heading"><span>Draft lesson</span><h2>{topic.title}</h2><p>{topic.introduction || 'This draft topic has no introduction yet.'}</p></div>
            <LearningTabs activeTab={tab} onChange={setTab} />
            <div role="tabpanel">
              {tab === 'lesson' && <LessonContent blocks={topic.content_blocks} />}
              {tab === 'examples' && <CodeExamplesPanel examples={topic.code_examples} />}
              {tab === 'interview' && <InterviewPanel questions={topic.interviews} />}
              {tab === 'exercises' && <PracticeExercisesPanel exercises={topic.exercises} />}
              {tab === 'materials' && <MaterialsPanel materials={topic.materials} downloadingId={null} onDownload={() => {}} />}
              {tab === 'quiz' && <section className="admin-preview-assessment">
                {topic.assessments.length ? topic.assessments.map((assessment) => <article key={assessment.id}><span className="eyebrow">DRAFT ASSESSMENT</span><h2>{assessment.title}</h2><p>{assessment.description}</p><p><strong>Passing score:</strong> {assessment.passing_percentage}%</p>{assessment.questions.map((question, index) => <div className="admin-preview-question" key={question.id}><span>QUESTION {index + 1} · {question.marks} MARKS</span><h3>{question.question_text}</h3>{question.code_snippet && <pre><code>{question.code_snippet}</code></pre>}<ol>{question.options.map((option) => <li key={option.id}>{option.option_text}</li>)}</ol></div>)}</article>) : <div className="learning-empty-panel"><FileText size={24} /><h2>No draft assessment</h2><p>Add an assessment in the Course Builder.</p></div>}
              </section>}
            </div>
          </> : <div className="admin-empty"><FileText size={28} /><h2>Select a topic</h2><p>Choose a topic from the draft curriculum.</p></div>}
        </main>
      </div>
    </div>
  )
}
