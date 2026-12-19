import { useCallback, useEffect, useState } from 'react'
import { ArrowDown, ArrowUp, ClipboardCheck, Copy, X } from 'lucide-react'
import { adminService } from '../../services/api'

function listItems(data) {
  return Array.isArray(data) ? data : data?.results || []
}

function getFieldErrors(requestError) {
  const data = requestError.data
  if (!data || typeof data !== 'object' || Array.isArray(data)) return {}
  if (data.detail && typeof data.detail === 'object' && !Array.isArray(data.detail)) return data.detail
  return Object.fromEntries(Object.entries(data).filter(([key]) => !['detail', 'message'].includes(key)))
}

function fieldErrorText(error) {
  if (Array.isArray(error)) return error.map(fieldErrorText).filter(Boolean).join(' ')
  if (error && typeof error === 'object') return Object.entries(error).map(([key, value]) => `${key}: ${fieldErrorText(value)}`).join('; ')
  return error ? String(error) : ''
}

function Toast({ message }) {
  return message ? <div className="admin-toast" role="status">{message}</div> : null
}

function PageHeader({ title, description, action }) {
  return <header className="admin-page-header"><div><span className="eyebrow">VISUAL MCQ EDITOR</span><h1>{title}</h1><p>{description}</p></div>{action}</header>
}

function EntityEditor({ title, fields, initial, onSave, onClose, busy, fieldErrors = {} }) {
  const [values, setValues] = useState(initial)
  const [dirty, setDirty] = useState(false)
  function change(name, value) {
    setDirty(true)
    setValues((current) => ({ ...current, [name]: value }))
  }
  function close() {
    if (dirty && !window.confirm('Discard unsaved changes?')) return
    onClose()
  }
  async function submit(event) {
    event.preventDefault()
    await onSave(values)
  }
  return <div className="admin-modal-backdrop"><section className="admin-modal" role="dialog" aria-modal="true"><header><div><span className="eyebrow">ASSESSMENT EDITOR</span><h2>{title}</h2></div><button type="button" className="icon-button" aria-label="Close editor" onClick={close}><X size={18} /></button></header><form onSubmit={submit}><div className="admin-form-grid">{fields.map(([name, label, type, options]) => {
    const error = fieldErrorText(fieldErrors[name])
    if (type === 'checkbox') return <label className="admin-checkbox" key={name}><input type="checkbox" checked={Boolean(values[name])} onChange={(event) => change(name, event.target.checked)} /><span>{label}</span>{error && <p className="admin-field-error" role="alert">{error}</p>}</label>
    if (type === 'textarea') return <label key={name}>{label}<textarea rows="4" value={values[name] ?? ''} onChange={(event) => change(name, event.target.value)} />{error && <p className="admin-field-error" role="alert">{error}</p>}</label>
    if (type === 'select') return <label key={name}>{label}<select value={values[name] ?? ''} onChange={(event) => change(name, event.target.value)}>{options.map((option) => <option value={option} key={option}>{option.replaceAll('_', ' ')}</option>)}</select>{error && <p className="admin-field-error" role="alert">{error}</p>}</label>
    return <label key={name}>{label}<input type={type} value={values[name] ?? ''} onChange={(event) => change(name, type === 'number' ? Number(event.target.value) : event.target.value)} />{error && <p className="admin-field-error" role="alert">{error}</p>}</label>
  })}</div><footer><button type="button" className="button button-outline" onClick={close}>Cancel</button><button type="submit" className="button button-primary" disabled={busy}>{busy ? 'Saving…' : 'Save Draft'}</button></footer></form></section></div>
}

function QuestionEditor({ initial, onSave, onClose, busy, fieldErrors = {} }) {
  const [values, setValues] = useState(initial)
  const [dirty, setDirty] = useState(false)
  function update(name, value) {
    setDirty(true)
    setValues((current) => ({ ...current, [name]: value }))
  }
  function updateOption(index, field, value) {
    setDirty(true)
    setValues((current) => ({
      ...current,
      options: current.options.map((option, optionIndex) => field === 'is_correct'
        ? { ...option, is_correct: optionIndex === index }
        : optionIndex === index ? { ...option, [field]: value } : option),
    }))
  }
  function close() {
    if (dirty && !window.confirm('Discard unsaved question changes?')) return
    onClose()
  }
  async function submit(event) {
    event.preventDefault()
    await onSave(values)
  }
  return <div className="admin-modal-backdrop"><section className="admin-modal admin-question-modal" role="dialog" aria-modal="true"><header><div><span className="eyebrow">MCQ QUESTION</span><h2>{initial.id ? 'Edit question' : 'Add question'}</h2></div><button type="button" className="icon-button" aria-label="Close question editor" onClick={close}><X size={18} /></button></header><form onSubmit={submit}><div className="admin-form-grid"><label>Question<textarea rows="4" value={values.question_text} onChange={(event) => update('question_text', event.target.value)} required />{fieldErrorText(fieldErrors.question_text) && <p className="admin-field-error" role="alert">{fieldErrorText(fieldErrors.question_text)}</p>}</label><label>Difficulty<select value={values.difficulty} onChange={(event) => update('difficulty', event.target.value)}><option>BEGINNER</option><option>INTERMEDIATE</option><option>ADVANCED</option></select>{fieldErrorText(fieldErrors.difficulty) && <p className="admin-field-error" role="alert">{fieldErrorText(fieldErrors.difficulty)}</p>}</label><label>Marks<input type="number" min="1" value={values.marks} onChange={(event) => update('marks', Number(event.target.value))} />{fieldErrorText(fieldErrors.marks) && <p className="admin-field-error" role="alert">{fieldErrorText(fieldErrors.marks)}</p>}</label><label>Programming language<input value={values.programming_language || ''} onChange={(event) => update('programming_language', event.target.value)} /></label><label className="admin-full-field">Code snippet<textarea rows="5" value={values.code_snippet || ''} onChange={(event) => update('code_snippet', event.target.value)} /></label><label className="admin-full-field">Explanation<textarea rows="4" value={values.explanation || ''} onChange={(event) => update('explanation', event.target.value)} /></label></div><div className="admin-option-editor"><span className="eyebrow">FOUR OPTIONS · ONE CORRECT</span>{values.options.map((option, index) => <label key={option.id || index}><input type="radio" name="correct-option" checked={option.is_correct} onChange={() => updateOption(index, 'is_correct', true)} /><input type="text" value={option.option_text} onChange={(event) => updateOption(index, 'option_text', event.target.value)} placeholder={`Option ${index + 1}`} required /></label>)}{fieldErrorText(fieldErrors.options) && <p className="admin-field-error" role="alert">{fieldErrorText(fieldErrors.options)}</p>}</div><footer><button type="button" className="button button-outline" onClick={close}>Cancel</button><button type="submit" className="button button-primary" disabled={busy}>{busy ? 'Saving…' : 'Save Draft'}</button></footer></form></section></div>
}

export default function AssessmentManager({ topicId, embedded = false }) {
  const [assessments, setAssessments] = useState([])
  const [assessmentId, setAssessmentId] = useState('')
  const [questions, setQuestions] = useState([])
  const [editingAssessment, setEditingAssessment] = useState(null)
  const [editingQuestion, setEditingQuestion] = useState(null)
  const [assessmentFieldErrors, setAssessmentFieldErrors] = useState({})
  const [questionFieldErrors, setQuestionFieldErrors] = useState({})
  const [error, setError] = useState('')
  const [toast, setToast] = useState('')
  const [busy, setBusy] = useState(false)
  const selectedAssessment = assessments.find((item) => String(item.id) === assessmentId)

  const loadAssessments = useCallback(async () => {
    try {
      const data = listItems(await adminService.cms.list('assessments', { topic: topicId }))
      setAssessments(data)
      setAssessmentId((current) => current && data.some((item) => item.id === Number(current)) ? current : String(data[0]?.id || ''))
      setError('')
    } catch (requestError) { setError(requestError.message) }
  }, [topicId])

  const loadQuestions = useCallback(async () => {
    if (!assessmentId) {
      setQuestions([])
      return
    }
    try { setQuestions(listItems(await adminService.cms.list('mcq-questions', { assessment: assessmentId }))) }
    catch (requestError) { setError(requestError.message) }
  }, [assessmentId])

  useEffect(() => {
    const timer = window.setTimeout(loadAssessments, 0)
    return () => window.clearTimeout(timer)
  }, [loadAssessments])
  useEffect(() => {
    const timer = window.setTimeout(loadQuestions, 0)
    return () => window.clearTimeout(timer)
  }, [loadQuestions])

  const emptyQuestion = {
    assessment: Number(assessmentId),
    question_text: '',
    question_type: 'SINGLE_CORRECT',
    difficulty: 'BEGINNER',
    programming_language: '',
    code_snippet: '',
    explanation: '',
    marks: 1,
    display_order: questions.length + 1,
    is_active: true,
    options: [
      { option_text: '', is_correct: true, display_order: 1 },
      { option_text: '', is_correct: false, display_order: 2 },
      { option_text: '', is_correct: false, display_order: 3 },
      { option_text: '', is_correct: false, display_order: 4 },
    ],
  }

  async function saveAssessment(payload) {
    setBusy(true)
    setAssessmentFieldErrors({})
    try {
      if (editingAssessment.id) await adminService.cms.update('assessments', editingAssessment.id, payload)
      else await adminService.cms.create('assessments', payload)
      setEditingAssessment(null)
      setToast('Assessment saved.')
      await loadAssessments()
    } catch (requestError) {
      setAssessmentFieldErrors(getFieldErrors(requestError))
      setError(fieldErrorText(requestError.data?.detail) || requestError.message)
    }
    finally { setBusy(false) }
  }

  async function saveQuestion(payload) {
    setBusy(true)
    setQuestionFieldErrors({})
    try {
      if (editingQuestion.id) await adminService.cms.update('mcq-questions', editingQuestion.id, payload)
      else await adminService.cms.create('mcq-questions', payload)
      setEditingQuestion(null)
      setToast('Question saved.')
      await loadQuestions()
    } catch (requestError) {
      setQuestionFieldErrors(getFieldErrors(requestError))
      setError(fieldErrorText(requestError.data?.detail) || requestError.message)
    }
    finally { setBusy(false) }
  }

  async function duplicateAssessment(item) {
    try {
      const result = await adminService.cms.action('assessments', item.id, 'duplicate')
      setToast('Assessment duplicated.')
      await loadAssessments()
      setAssessmentId(String(result.id))
    } catch (requestError) { setError(requestError.data?.detail || requestError.message) }
  }

  async function toggleAssessmentPublication(item) {
    try {
      await adminService.cms.action(
        'assessments',
        item.id,
        item.is_published ? 'unpublish' : 'publish',
      )
      setToast(item.is_published ? 'Assessment unpublished.' : 'Assessment published.')
      await loadAssessments()
    } catch (requestError) {
      setError(fieldErrorText(requestError.data?.detail) || requestError.message)
    }
  }

  async function removeAssessment(item) {
    if (!window.confirm(`Delete assessment "${item.title}"? If attempts exist, it will be hidden and archived instead.`)) return
    try {
      const result = await adminService.cms.delete('assessments', item.id)
      setToast(result?.archived ? result.detail : 'Assessment deleted.')
      await loadAssessments()
    } catch (requestError) {
      setError(fieldErrorText(requestError.data?.detail) || requestError.message)
    }
  }

  async function moveAssessment(index, direction) {
    const target = index + direction
    if (target < 0 || target >= assessments.length) return
    const next = [...assessments]
    ;[next[index], next[target]] = [next[target], next[index]]
    try {
      await adminService.cms.reorder('assessments', Number(topicId), next.map((item) => item.id))
      setAssessments(next)
      setToast('Assessment order saved.')
    } catch (requestError) {
      setError(fieldErrorText(requestError.data?.detail) || requestError.message)
    }
  }

  async function moveQuestion(index, direction) {
    const next = [...questions]
    const target = index + direction
    if (target < 0 || target >= next.length) return
    ;[next[index], next[target]] = [next[target], next[index]]
    try {
      await adminService.cms.reorder('questions', Number(assessmentId), next.map((item) => item.id))
      setQuestions(next)
      setToast('Question order saved.')
    } catch (requestError) { setError(requestError.data?.detail || requestError.message) }
  }

  const assessmentFields = [
    ['title', 'Assessment title', 'text'], ['description', 'Description', 'textarea'],
    ['passing_percentage', 'Passing %', 'number'], ['time_limit_minutes', 'Time limit (minutes)', 'number'],
    ['max_attempts', 'Maximum attempts', 'number'], ['is_required', 'Required', 'checkbox'],
    ['shuffle_questions', 'Shuffle questions', 'checkbox'], ['shuffle_options', 'Shuffle options', 'checkbox'],
    ['display_order', 'Display order', 'number'],
  ]
  const editableAssessmentFields = assessmentFields

  return <section className="admin-assessment-manager">
    {embedded
      ? <header className="admin-embedded-crud-heading"><div><h3>Assessments and MCQs</h3><p>Create draft assessments and manage their four-option questions.</p></div><button type="button" className="button button-primary" onClick={() => { setAssessmentFieldErrors({}); setEditingAssessment({ topic: Number(topicId), is_required: true, passing_percentage: 80, shuffle_questions: true, shuffle_options: true, display_order: assessments.length + 1 }) }}>Create assessment</button></header>
      : <PageHeader title="Assessments" description="Create draft assessments and manage secure, four-option MCQs." action={<button type="button" className="button button-primary" onClick={() => { setAssessmentFieldErrors({}); setEditingAssessment({ topic: Number(topicId), is_required: true, passing_percentage: 80, shuffle_questions: true, shuffle_options: true, display_order: assessments.length + 1 }) }}>Create assessment</button>} />}
    {toast && <Toast message={toast} />}{error && <div className="admin-alert">{error}</div>}
    <div className="admin-assessment-layout">
      <aside><h2>Assessments</h2>{assessments.map((item, index) => <article className={String(item.id) === assessmentId ? 'active' : ''} key={item.id}><button type="button" onClick={() => setAssessmentId(String(item.id))}><strong>{item.title}</strong><span>{item.questions?.length || 0} questions · {item.passing_percentage}% pass{item.ever_published ? ' · Published history' : item.is_published ? ' · Published' : ' · Draft'}</span></button><div><button type="button" onClick={() => { setAssessmentFieldErrors({}); setEditingAssessment(item) }} aria-label={`Edit ${item.title}`}>Edit</button><button type="button" onClick={() => duplicateAssessment(item)} aria-label={`Duplicate ${item.title}`}><Copy size={13} /></button><button type="button" onClick={() => toggleAssessmentPublication(item)}>{item.is_published ? 'Unpublish' : 'Publish'}</button><button type="button" className="danger" onClick={() => removeAssessment(item)}>Delete</button><button type="button" disabled={index === 0} onClick={() => moveAssessment(index, -1)} aria-label={`Move ${item.title} up`}><ArrowUp size={13} /></button><button type="button" disabled={index === assessments.length - 1} onClick={() => moveAssessment(index, 1)} aria-label={`Move ${item.title} down`}><ArrowDown size={13} /></button></div></article>)}{!assessments.length && <p>No assessments yet.</p>}</aside>
      <div><div className="admin-question-toolbar"><div><span className="eyebrow">MCQ QUESTIONS</span><h2>{selectedAssessment?.title || 'Select an assessment'}</h2></div>{assessmentId && <button type="button" className="button button-primary" onClick={() => { setQuestionFieldErrors({}); setEditingQuestion(emptyQuestion) }}>Add question</button>}</div><div className="admin-question-list">{questions.map((question, index) => <article key={question.id}><div className="admin-question-heading"><span>QUESTION {index + 1}</span><div><button type="button" disabled={index === 0} onClick={() => moveQuestion(index, -1)} aria-label="Move question up"><ArrowUp size={15} /></button><button type="button" disabled={index === questions.length - 1} onClick={() => moveQuestion(index, 1)} aria-label="Move question down"><ArrowDown size={15} /></button><button type="button" onClick={() => { setQuestionFieldErrors({}); setEditingQuestion(question) }}>Edit</button><button type="button" className="danger" onClick={async () => { if (window.confirm('Delete this question? Existing attempt snapshots remain unchanged.')) { try { await adminService.cms.delete('mcq-questions', question.id); setToast('Question deleted.'); await loadQuestions() } catch (requestError) { setError(fieldErrorText(requestError.data?.detail) || requestError.message) } } }}>Delete</button></div></div><h3>{question.question_text}</h3><p>{question.difficulty} · {question.marks} marks</p><ol>{question.options.map((option) => <li className={option.is_correct ? 'correct' : ''} key={option.id}>{option.option_text}{option.is_correct && <strong>Correct</strong>}</li>)}</ol></article>)}{!questions.length && assessmentId && <div className="admin-empty"><ClipboardCheck size={26} /><h2>No questions yet</h2><p>Add four options and mark exactly one correct answer.</p></div>}</div></div>
    </div>
    {editingAssessment && <EntityEditor title={editingAssessment.id ? 'Edit assessment' : 'Create assessment'} fields={editableAssessmentFields} initial={editingAssessment} onSave={saveAssessment} onClose={() => setEditingAssessment(null)} busy={busy} fieldErrors={assessmentFieldErrors} />}
    {editingQuestion && <QuestionEditor initial={editingQuestion} onSave={saveQuestion} onClose={() => setEditingQuestion(null)} busy={busy} fieldErrors={questionFieldErrors} />}
  </section>
}
