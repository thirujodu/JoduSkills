import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowDown, ArrowLeft, ArrowUp, Bold, BookOpen, Braces, Check, ClipboardCheck,
  Code2, Copy, Download, Eye, FileJson, FileText, Heading1, Heading2, Heading3,
  Image, Italic, Link2, List, ListOrdered, MoreHorizontal, Plus, Redo2, Save,
  Info, MessageSquareQuote, Paperclip, Search, Send, Settings2, Table2, Trash2, TriangleAlert, Undo2, Upload, X,
} from 'lucide-react'
import { adminService } from '../../services/api'
import LearningTabs from '../learning/LearningTabs'
import LessonHero from '../learning/LessonHero'
import LessonContent from '../learning/LessonContent'
import CodeBlock from '../learning/CodeBlock'
import CodeExamplesPanel from '../learning/CodeExamplesPanel'
import InterviewPanel from '../learning/InterviewPanel'
import PracticeExercisesPanel from '../learning/PracticeExercisesPanel'
import MaterialsPanel from '../learning/MaterialsPanel'
import AssessmentPanel from '../learning/AssessmentPanel'
import { parseTopicMarkdown } from '../../utils/topicMarkdown'
import sanitizeRichText from '../../utils/sanitizeRichText'
import '../../styles/topic-editor.css'

const resourceTabs = [
  { key: 'code_examples', label: 'Examples' },
  { key: 'interview_questions', label: 'Interview Q&A' },
  { key: 'practice_exercises', label: 'Practice' },
  { key: 'assessments', label: 'MCQs' },
  { key: 'study_materials', label: 'Materials' },
]

const resourceApiNames = {
  content_blocks: 'content-blocks',
  code_examples: 'code-examples',
  interview_questions: 'interview-questions',
  practice_exercises: 'practice-exercises',
  study_materials: 'study-materials',
  assessments: 'assessments',
  projects: 'projects',
}

const blockLibrary = [
  { type: 'h1', label: 'Heading 1', group: 'Text', Icon: Heading1 },
  { type: 'h2', label: 'Heading 2', group: 'Text', Icon: Heading2 },
  { type: 'h3', label: 'Heading 3', group: 'Text', Icon: Heading3 },
  { type: 'paragraph', label: 'Paragraph', group: 'Text', Icon: FileText },
  { type: 'rich_text', label: 'Rich text', group: 'Text', Icon: Braces },
  { type: 'quote', label: 'Quote', group: 'Text', Icon: MessageSquareQuote },
  { type: 'bullet_list', label: 'Bullet list', group: 'Lists', Icon: List },
  { type: 'numbered_list', label: 'Numbered list', group: 'Lists', Icon: ListOrdered },
  { type: 'table', label: 'Table', group: 'Structured', Icon: Table2 },
  { type: 'code', label: 'Code block', group: 'Code', Icon: Code2 },
  { type: 'output', label: 'Code output', group: 'Code', Icon: ClipboardCheck },
  { type: 'image', label: 'Image', group: 'Media', Icon: Image },
  { type: 'attachment', label: 'File attachment', group: 'Media', Icon: Paperclip },
  { type: 'info', label: 'Information box', group: 'Callouts', Icon: Info },
  { type: 'warning', label: 'Warning box', group: 'Callouts', Icon: TriangleAlert },
  { type: 'success', label: 'Success box', group: 'Callouts', Icon: Check },
  { type: 'divider', label: 'Divider', group: 'Structured', Icon: Plus },
]

const difficultyOptions = ['BEGINNER', 'INTERMEDIATE', 'ADVANCED']
const questionTypes = ['CONCEPTUAL', 'PRACTICAL', 'CODING', 'SCENARIO_BASED', 'OUTPUT_BASED', 'DEBUGGING', 'COMPARISON']
const materialTypes = ['PDF', 'DOCUMENT', 'PRESENTATION', 'CHEAT_SHEET', 'SOURCE_CODE', 'EXTERNAL_LINK']
const blockTypeForEditor = {
  heading: 'HEADING',
  paragraph: 'PARAGRAPH',
  rich_text: 'RICH_TEXT',
  quote: 'RICH_TEXT',
  bullet_list: 'BULLET_LIST',
  numbered_list: 'NUMBERED_LIST',
  table: 'TABLE',
  code: 'CODE',
  output: 'OUTPUT',
  image: 'IMAGE',
  attachment: 'RICH_TEXT',
  info: 'NOTE',
  warning: 'WARNING',
  success: 'SUMMARY',
  divider: 'NOTE',
}
function clientKey() {
  return `editor-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`
}

function rowsFromResponse(response) {
  if (Array.isArray(response)) return response
  if (Array.isArray(response?.results)) return response.results
  if (Array.isArray(response?.items)) return response.items
  if (Array.isArray(response?.data)) return response.data
  return []
}

function normalizeRows(rows, collection) {
  return rows.map((row, index) => {
    const normalized = {
      ...row,
      _editorKey: `${collection}-${row.id ?? clientKey()}-${index}`,
      display_order: index + 1,
      image_upload: null,
      file_upload: null,
    }
    if (collection === 'content_blocks') {
      normalized.structured_data = row.structured_data && typeof row.structured_data === 'object' ? row.structured_data : {}
      if (row.block_type === 'HEADING' && !row.heading) normalized.heading = row.body || ''
    }
    return normalized
  })
}

function makeDocument(topic, collectionRows) {
  const document = {
    topic: {
      id: topic.id,
      title: topic.title || '',
      slug: topic.slug || '',
      introduction: topic.introduction || '',
      learning_objectives: topic.learning_objectives || '',
      estimated_read_time_minutes: topic.estimated_read_time_minutes || 0,
      requires_assessment: Boolean(topic.requires_assessment),
      is_published: Boolean(topic.is_published),
      ever_published: Boolean(topic.ever_published),
      has_content: Boolean(topic.has_content),
      has_draft_changes: Boolean(topic.has_draft_changes),
      pending_deletions: topic.pending_deletions || {},
    },
  }
  for (const key of Object.keys(resourceApiNames)) {
    document[key] = normalizeRows(collectionRows[key] || [], key)
  }
  document.assessments = normalizeRows(collectionRows.assessments || [], 'assessments')
  return document
}

function stripEditorFields(value) {
  if (Array.isArray(value)) return value.map(stripEditorFields)
  if (!value || typeof value !== 'object') return value
  const result = {}
  for (const [key, nested] of Object.entries(value)) {
    if (key.startsWith('_') || ['image_upload', 'file_upload', 'image_preview_url', 'has_draft_changes', 'pending_deletions'].includes(key)) continue
    result[key] = stripEditorFields(nested)
  }
  return result
}

function toPayload(document) {
  const topic = stripEditorFields(document.topic)
  for (const key of Object.keys(resourceApiNames)) {
    topic[key] = document[key].map((row, index) => ({
      ...stripEditorFields(row),
      display_order: index + 1,
    }))
  }
  topic.assessments = document.assessments.map((assessment, index) => ({
    ...stripEditorFields(assessment),
    display_order: index + 1,
    questions: (assessment.questions || []).map((question, questionIndex) => ({
      ...stripEditorFields(question),
      display_order: questionIndex + 1,
      options: (question.options || []).map((option, optionIndex) => ({
        ...stripEditorFields(option),
        display_order: optionIndex + 1,
      })),
    })),
  }))
  return { format_version: 1, topic }
}

function createMultipart(document) {
  const payload = toPayload(document)
  const formData = new FormData()
  for (const key of Object.keys(resourceApiNames)) {
    const fileKey = key === 'content_blocks' ? 'image_upload_key' : key === 'study_materials' ? 'file_upload_key' : null
    if (!fileKey) continue
    payload.topic[key].forEach((row, index) => {
      const upload = document[key][index][key === 'content_blocks' ? 'image_upload' : 'file_upload']
      if (upload) {
        const uploadKey = `${key}-${index}`
        row[fileKey] = uploadKey
        formData.append(uploadKey, upload)
      }
    })
  }
  formData.append('payload', JSON.stringify(payload))
  return formData
}

function flattenMessages(value, prefix = '') {
  if (Array.isArray(value)) return value.flatMap((item) => flattenMessages(item, prefix))
  if (value && typeof value === 'object') {
    return Object.entries(value).flatMap(([key, item]) => flattenMessages(item, prefix ? `${prefix}.${key}` : key))
  }
  if (typeof value !== 'string' || !value.trim()) return []
  return [{ path: prefix, message: value }]
}

function errorMessages(error) {
  const status = Number(error?.status)
  if (status >= 500) {
    return [{
      path: '',
      message: `Unexpected server error (HTTP ${status}). Your saved changes remain drafts. Try again later or contact support.`,
      unexpected: true,
    }]
  }
  return flattenMessages(error?.data || error?.message || 'The request could not be completed.')
}

function assessmentHasValidQuestions(assessment) {
  const questions = (assessment.questions || []).filter((question) => question.is_active !== false)
  return questions.length > 0 && questions.every((question) => {
    const options = Array.isArray(question.options) ? question.options : []
    return Number(question.marks) >= 1
      && options.length >= 2
      && options.filter((option) => Boolean(option.is_correct)).length === 1
  })
}

function isAssessmentReadyForReview(assessment) {
  return assessment.id
    && (!assessment.is_published || assessment.has_draft_changes)
    && (assessment.is_required || assessmentHasValidQuestions(assessment))
}

function createBlock(type) {
  const level = type === 'h1' ? 1 : type === 'h3' ? 3 : 2
  const editorType = type.startsWith('h') ? 'heading' : type
  return {
    _editorKey: clientKey(),
    block_type: blockTypeForEditor[editorType] || 'PARAGRAPH',
    heading: type.startsWith('h') ? 'Section heading' : '',
    body: type === 'paragraph' ? '' : type === 'quote' ? 'Quote text' : type === 'attachment' ? 'Open attachment' : '',
    programming_language: type === 'code' ? 'Python' : '',
    source_code: type === 'code' ? '' : '',
    expected_output: '',
    image_alt_text: '',
    structured_data: {
      editor_type: editorType,
      ...(type.startsWith('h') ? { heading_level: level } : {}),
      ...(type === 'bullet_list' || type === 'numbered_list' ? { items: [''] } : {}),
      ...(type === 'table' ? { headers: ['Column 1', 'Column 2'], rows: [['', '']] } : {}),
      ...(type === 'attachment' ? { url: '', title: 'Open attachment' } : {}),
      ...(type === 'image' ? { url: '' } : {}),
    },
    display_order: 0,
    is_published: false,
    ever_published: false,
    image_upload: null,
    file_upload: null,
  }
}

function cloneAsNew(row, collection) {
  const omit = new Set([
    'id', 'is_published', 'ever_published', 'created_at', 'updated_at', 'topic',
    'course', 'assessment', 'image_url', 'file_name', 'download_url', '_editorKey',
    'image_upload', 'file_upload', 'image_preview_url',
  ])
  const clone = (value) => {
    if (Array.isArray(value)) return value.map(clone)
    if (!value || typeof value !== 'object') return value
    return Object.fromEntries(Object.entries(value).filter(([key]) => !omit.has(key)).map(([key, nested]) => [key, clone(nested)]))
  }
  const copy = clone(row)
  if (collection === 'content_blocks' && row.image_upload) {
    copy.image_upload = row.image_upload
    copy.image_preview_url = URL.createObjectURL(row.image_upload)
  }
  if (collection === 'study_materials' && row.file_upload) copy.file_upload = row.file_upload
  if (collection === 'content_blocks' && copy.block_type === 'IMAGE' && !copy.structured_data?.url && row.image_url) {
    copy.structured_data = { ...(copy.structured_data || {}), url: row.image_url }
  }
  return {
    ...copy,
    _editorKey: clientKey(),
    display_order: 0,
    is_published: false,
    ever_published: false,
    image_upload: copy.image_upload || null,
    file_upload: copy.file_upload || null,
  }
}

function initialResource(collection, order) {
  const defaults = {
    code_examples: { title: '', description: '', programming_language: 'Python', source_code: '', sample_input: '', expected_output: '', explanation: '', difficulty: 'BEGINNER' },
    interview_questions: { question: '', short_answer: '', detailed_answer: '', difficulty: 'BEGINNER', question_type: 'CONCEPTUAL', programming_language: '', code_example: '', expected_output: '', explanation: '', tags: [], is_important: false },
    practice_exercises: { title: '', problem_statement: '', requirements: [], difficulty: 'BEGINNER', programming_language: 'Python', sample_input: '', expected_output: '', hints: [], solution_code: '', solution_explanation: '' },
    study_materials: { title: '', description: '', resource_type: 'DOCUMENT', external_url: '', file_upload: null },
    projects: { title: '', slug: '', description: '', problem_statement: '', requirements: [], technologies: [], instructions: '', expected_result: '', difficulty: 'BEGINNER', estimated_duration: 0 },
  }
  if (collection === 'assessments') {
    return {
      _editorKey: clientKey(),
      title: '',
      description: '',
      passing_percentage: 80,
      time_limit_minutes: null,
      max_attempts: null,
      is_required: false,
      shuffle_questions: false,
      shuffle_options: false,
      display_order: order,
      is_published: false,
      questions: [{
        _editorKey: clientKey(),
        question_text: '',
        question_type: 'SINGLE_CORRECT',
        difficulty: 'BEGINNER',
        programming_language: '',
        code_snippet: '',
        explanation: '',
        marks: 1,
        display_order: 1,
        is_active: true,
        options: Array.from({ length: 4 }, (_, index) => ({
          _editorKey: clientKey(),
          option_text: '',
          is_correct: index === 0,
          display_order: index + 1,
        })),
      }],
    }
  }
  return {
    ...defaults[collection],
    _editorKey: clientKey(),
    display_order: order,
    is_published: false,
    ever_published: false,
    file_upload: null,
  }
}

function normalizeImportedDocument(source, currentTopic) {
  if (!source || source.format_version !== 1 || !source.topic || typeof source.topic !== 'object') {
    throw new Error('Import must use the topic editor JSON schema with format_version 1 and a topic object.')
  }
  const requiredCollections = Object.keys(resourceApiNames)
  for (const collection of [...requiredCollections, 'assessments']) {
    if (!Array.isArray(source.topic[collection])) {
      throw new Error(`The topic JSON must include the "${collection}" array. No content was imported.`)
    }
  }
  const sameTopic = String(source.topic.id || '') === String(currentTopic.id)
  const withoutIds = (value) => {
    if (Array.isArray(value)) return value.map(withoutIds)
    if (!value || typeof value !== 'object') return value
    return Object.fromEntries(Object.entries(value)
      .filter(([key]) => !['id', 'is_published', 'ever_published'].includes(key))
      .map(([key, nested]) => [key, withoutIds(nested)]))
  }
  const importedTopic = sameTopic ? source.topic : withoutIds(source.topic)
  const next = {
    topic: {
      ...currentTopic,
      ...importedTopic,
      id: currentTopic.id,
      is_published: currentTopic.is_published,
      ever_published: currentTopic.ever_published,
    },
  }
  for (const collection of requiredCollections) {
    next[collection] = normalizeRows(importedTopic[collection], collection)
      .map((row) => ({ ...row, is_published: false, ever_published: false }))
  }
  next.assessments = normalizeRows(importedTopic.assessments, 'assessments')
    .map((row) => ({ ...row, is_published: false, ever_published: false }))
  return next
}

function orderRows(rows, index, direction) {
  const next = [...rows]
  const target = index + direction
  if (target < 0 || target >= next.length) return rows
  ;[next[index], next[target]] = [next[target], next[index]]
  return next.map((row, rowIndex) => ({ ...row, display_order: rowIndex + 1 }))
}

function getEditorType(block) {
  if (block.structured_data?.editor_type) return block.structured_data.editor_type
  return ({
    HEADING: 'heading',
    PARAGRAPH: 'paragraph',
    RICH_TEXT: 'rich_text',
    CODE: 'code',
    OUTPUT: 'output',
    IMAGE: 'image',
    TABLE: 'table',
    BULLET_LIST: 'bullet_list',
    NUMBERED_LIST: 'numbered_list',
    NOTE: 'info',
    TIP: 'success',
    WARNING: 'warning',
    SUMMARY: 'success',
  })[block.block_type] || 'paragraph'
}

function Field({ label, value, onChange, multiline = false, type = 'text', options, disabled = false, rows = 3 }) {
  if (type === 'checkbox') {
    return <label className="topic-editor-checkbox"><input type="checkbox" checked={Boolean(value)} disabled={disabled} onChange={(event) => onChange(event.target.checked)} /><span>{label}</span></label>
  }
  if (options) {
    return <label className="topic-editor-field"><span>{label}</span><select value={value ?? ''} disabled={disabled} onChange={(event) => onChange(event.target.value)}>{options.map((option) => <option value={option} key={option}>{option.replaceAll('_', ' ')}</option>)}</select></label>
  }
  const Input = multiline ? 'textarea' : 'input'
  return <label className={`topic-editor-field ${multiline ? 'wide' : ''}`}><span>{label}</span><Input type={multiline ? undefined : type} rows={multiline ? rows : undefined} value={value ?? ''} disabled={disabled} onChange={(event) => onChange(type === 'number' ? (event.target.value === '' ? '' : Number(event.target.value)) : event.target.value)} /></label>
}

function ResourceForm({ collection, row, onChange }) {
  const set = (key, value) => onChange({ ...row, [key]: value })
  const lineArray = (key) => (Array.isArray(row[key]) ? row[key] : []).join('\n')
  const setLineArray = (key, value) => set(key, value.split(/\r?\n/).map((item) => item.trim()).filter(Boolean))

  if (collection === 'assessments') {
    return <AssessmentResourceForm assessment={row} onChange={onChange} />
  }
  const common = {
    code_examples: [
      ['title', 'Title'], ['description', 'Description', 'area'], ['programming_language', 'Language'],
      ['source_code', 'Source code', 'code'], ['sample_input', 'Sample input', 'area'],
      ['expected_output', 'Expected output', 'area'], ['explanation', 'Explanation', 'area'],
      ['difficulty', 'Difficulty', 'select', difficultyOptions],
    ],
    interview_questions: [
      ['question', 'Question', 'area'], ['short_answer', 'Short answer', 'area'],
      ['detailed_answer', 'Detailed answer', 'area'], ['difficulty', 'Difficulty', 'select', difficultyOptions],
      ['question_type', 'Question type', 'select', questionTypes], ['programming_language', 'Language'],
      ['code_example', 'Code example', 'code'], ['expected_output', 'Expected output', 'area'],
      ['explanation', 'Explanation', 'area'], ['tags', 'Tags (one per line)', 'lines'],
    ],
    practice_exercises: [
      ['title', 'Title'], ['problem_statement', 'Problem statement', 'area'],
      ['requirements', 'Requirements (one per line)', 'lines'], ['difficulty', 'Difficulty', 'select', difficultyOptions],
      ['programming_language', 'Language'], ['sample_input', 'Sample input', 'area'],
      ['expected_output', 'Expected output', 'area'], ['hints', 'Hints (one per line)', 'lines'],
      ['solution_code', 'Solution code', 'code'], ['solution_explanation', 'Solution explanation', 'area'],
    ],
    study_materials: [
      ['title', 'Title'], ['description', 'Description', 'area'],
      ['resource_type', 'Resource type', 'select', materialTypes], ['external_url', 'External URL'],
    ],
    projects: [
      ['title', 'Title'], ['slug', 'Slug'], ['description', 'Description', 'area'],
      ['problem_statement', 'Problem statement', 'area'], ['requirements', 'Requirements (one per line)', 'lines'],
      ['technologies', 'Technologies (one per line)', 'lines'], ['instructions', 'Instructions', 'area'],
      ['expected_result', 'Expected result', 'area'], ['difficulty', 'Difficulty', 'select', difficultyOptions],
      ['estimated_duration', 'Estimated duration (minutes)', 'number'],
    ],
  }[collection]

  return <div className="topic-editor-resource-fields">
    {common.map(([key, label, kind, options]) => {
      if (kind === 'lines') {
        return <Field key={key} label={label} value={lineArray(key)} multiline rows={3} onChange={(value) => setLineArray(key, value)} />
      }
      if (kind === 'area' || kind === 'code') {
        return <Field key={key} label={label} value={row[key]} multiline rows={kind === 'code' ? 8 : 3} onChange={(value) => set(key, value)} />
      }
      if (kind === 'select') {
        return <Field key={key} label={label} value={row[key]} options={options} onChange={(value) => set(key, value)} />
      }
      return <Field key={key} label={label} value={row[key]} type={kind === 'number' ? 'number' : 'text'} onChange={(value) => set(key, value)} />
    })}
    {collection === 'interview_questions' && <Field label="Important question" type="checkbox" value={row.is_important} onChange={(value) => set('is_important', value)} />}
    {collection === 'study_materials' && <label className="topic-editor-field wide"><span>Upload file</span><input type="file" onChange={(event) => set('file_upload', event.target.files?.[0] || null)} /><small>{row.file_name || row.file || 'No file selected'}</small></label>}
  </div>
}

function AssessmentResourceForm({ assessment, onChange }) {
  function updateQuestion(index, patch) {
    onChange({ ...assessment, questions: assessment.questions.map((question, questionIndex) => questionIndex === index ? { ...question, ...patch } : question) })
  }
  function updateOption(questionIndex, optionIndex, patch) {
    const question = assessment.questions[questionIndex]
    updateQuestion(questionIndex, {
      options: question.options.map((option, index) => index === optionIndex ? { ...option, ...patch } : option),
    })
  }
  function addQuestion() {
    onChange({
      ...assessment,
      questions: [...assessment.questions, {
        _editorKey: clientKey(), question_text: '', question_type: 'SINGLE_CORRECT',
        difficulty: 'BEGINNER', programming_language: '', code_snippet: '',
        explanation: '', marks: 1, display_order: assessment.questions.length + 1,
        is_active: true, options: Array.from({ length: 4 }, (_, index) => ({
          _editorKey: clientKey(), option_text: '', is_correct: index === 0, display_order: index + 1,
        })),
      }],
    })
  }
  function removeQuestion(index) {
    onChange({ ...assessment, questions: assessment.questions.filter((_, questionIndex) => questionIndex !== index).map((item, order) => ({ ...item, display_order: order + 1 })) })
  }

  return <div className="topic-editor-assessment-form">
    <div className="topic-editor-resource-fields">
      <Field label="Assessment title" value={assessment.title} onChange={(value) => onChange({ ...assessment, title: value })} />
      <Field label="Passing percentage" type="number" value={assessment.passing_percentage} onChange={(value) => onChange({ ...assessment, passing_percentage: value })} />
      <Field label="Description" multiline value={assessment.description} onChange={(value) => onChange({ ...assessment, description: value })} />
      <Field label="Time limit (minutes)" type="number" value={assessment.time_limit_minutes} onChange={(value) => onChange({ ...assessment, time_limit_minutes: value })} />
      <Field label="Maximum attempts" type="number" value={assessment.max_attempts} onChange={(value) => onChange({ ...assessment, max_attempts: value })} />
      <Field label="Required assessment" type="checkbox" value={assessment.is_required} onChange={(value) => onChange({ ...assessment, is_required: value })} />
      <Field label="Shuffle questions" type="checkbox" value={assessment.shuffle_questions} onChange={(value) => onChange({ ...assessment, shuffle_questions: value })} />
      <Field label="Shuffle options" type="checkbox" value={assessment.shuffle_options} onChange={(value) => onChange({ ...assessment, shuffle_options: value })} />
    </div>
    <div className="topic-editor-question-list">
      {(assessment.questions || []).map((question, questionIndex) => <article className="topic-editor-question" key={question._editorKey || question.id || questionIndex}>
        <header><strong>Question {questionIndex + 1}</strong><button type="button" className="topic-editor-icon-button danger" onClick={() => removeQuestion(questionIndex)} aria-label={`Delete question ${questionIndex + 1}`}><Trash2 size={15} /></button></header>
        <div className="topic-editor-resource-fields">
          <Field label="Question text" multiline value={question.question_text} onChange={(value) => updateQuestion(questionIndex, { question_text: value })} />
          <Field label="Difficulty" value={question.difficulty} options={difficultyOptions} onChange={(value) => updateQuestion(questionIndex, { difficulty: value })} />
          <Field label="Code snippet" multiline value={question.code_snippet} onChange={(value) => updateQuestion(questionIndex, { code_snippet: value })} />
          <Field label="Explanation" multiline value={question.explanation} onChange={(value) => updateQuestion(questionIndex, { explanation: value })} />
          <Field label="Marks" type="number" value={question.marks} onChange={(value) => updateQuestion(questionIndex, { marks: value })} />
        </div>
        <fieldset className="topic-editor-options"><legend>Options (select exactly one correct answer)</legend>
          {(question.options || []).map((option, optionIndex) => <div className="topic-editor-option" key={option._editorKey || option.id || optionIndex}>
            <label><input type="radio" name={`correct-${question._editorKey || question.id || questionIndex}`} checked={Boolean(option.is_correct)} onChange={() => {
              const nextOptions = question.options.map((candidate, candidateIndex) => ({ ...candidate, is_correct: candidateIndex === optionIndex }))
              updateQuestion(questionIndex, { options: nextOptions })
            }} /><span>Correct</span></label>
            <input value={option.option_text || ''} aria-label={`Option ${optionIndex + 1}`} onChange={(event) => updateOption(questionIndex, optionIndex, { option_text: event.target.value })} />
          </div>)}
        </fieldset>
      </article>)}
      <button type="button" className="button button-outline" onClick={addQuestion}><Plus size={15} /> Add question</button>
    </div>
  </div>
}

function escapeEditorHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;')
}

function editableBlockHtml(block) {
  const type = getEditorType(block)
  const structured = block.structured_data || {}
  const heading = escapeEditorHtml(block.heading)
  const body = escapeEditorHtml(block.body).replace(/\r?\n/g, '<br>')
  if (type === 'heading') {
    const level = Math.min(3, Math.max(1, Number(structured.heading_level) || 2))
    return `<h${level}>${heading || body}</h${level}>`
  }
  if (type === 'rich_text') return sanitizeRichText(block.body || '<p>Write here…</p>')
  if (type === 'quote') return `<blockquote>${body || 'Write a quote…'}</blockquote>`
  if (['info', 'warning', 'success'].includes(type)) {
    return `<div class="topic-editor-edit-callout"><strong data-editor-heading>${heading}</strong><p data-editor-body>${body || 'Write a note…'}</p></div>`
  }
  if (type === 'bullet_list' || type === 'numbered_list') {
    const listTag = type === 'bullet_list' ? 'ul' : 'ol'
    const items = Array.isArray(structured.items) ? structured.items : (block.body || '').split(/\r?\n/)
    return `<${listTag}>${items.map((item) => `<li>${escapeEditorHtml(item)}</li>`).join('') || '<li><br></li>'}</${listTag}>`
  }
  if (type === 'table') {
    const headers = Array.isArray(structured.headers) ? structured.headers : []
    const rows = Array.isArray(structured.rows) ? structured.rows : []
    return `<table class="topic-editor-edit-table"><thead><tr>${headers.map((item) => `<th>${escapeEditorHtml(item)}</th>`).join('')}</tr></thead><tbody>${rows.map((row) => `<tr>${row.map((cell) => `<td>${escapeEditorHtml(cell)}</td>`).join('')}</tr>`).join('')}</tbody></table>`
  }
  return `<p>${body || 'Click to start writing…'}</p>`
}

function patchFromEditableBlock(block, root) {
  const type = getEditorType(block)
  const structured = block.structured_data || {}
  if (type === 'heading') return { heading: root.textContent }
  if (type === 'rich_text') return { body: sanitizeRichText(root.innerHTML) }
  if (type === 'paragraph') {
    if (root.querySelector('strong,b,em,i,a,ul,ol,code,pre,blockquote')) {
      return {
        block_type: 'RICH_TEXT',
        body: sanitizeRichText(root.innerHTML),
        structured_data: { ...structured, editor_type: 'rich_text' },
      }
    }
    return { body: root.innerText }
  }
  if (type === 'quote') return { body: root.innerText }
  if (['info', 'warning', 'success'].includes(type)) {
    return {
      heading: root.querySelector('[data-editor-heading]')?.textContent || '',
      body: root.querySelector('[data-editor-body]')?.innerText || '',
    }
  }
  if (type === 'bullet_list' || type === 'numbered_list') {
    const items = Array.from(root.querySelectorAll('li')).map((item) => item.innerText.trim())
    return { body: items.join('\n'), structured_data: { ...structured, items } }
  }
  if (type === 'table') {
    const rows = Array.from(root.querySelectorAll('tr')).map((row) => Array.from(row.querySelectorAll('th,td')).map((cell) => cell.innerText.trim()))
    return {
      structured_data: {
        ...structured,
        headers: rows[0] || [],
        rows: rows.slice(1),
      },
    }
  }
  return {}
}

function StudentPreview({ document, course }) {
  const [activeTab, setActiveTab] = useState('lesson')
  const [previewNotice, setPreviewNotice] = useState('')
  const { topic } = document
  const blocks = document.content_blocks.map((row, index) => ({
    ...row,
    id: row.id || row._editorKey || index + 1,
    image_url: row.image_preview_url || row.image_url || row.structured_data?.url,
  }))
  const examples = document.code_examples.map((row, index) => ({ ...row, id: row.id || row._editorKey || index + 1 }))
  const interviews = document.interview_questions.map((row, index) => ({ ...row, id: row.id || row._editorKey || index + 1 }))
  const exercises = document.practice_exercises.map((row, index) => ({ ...row, id: row.id || row._editorKey || index + 1 }))
  const materials = document.study_materials.map((row, index) => ({ ...row, id: row.id || row._editorKey || index + 1 }))
  const assessments = document.assessments.map((assessment, index) => ({
    ...assessment,
    id: assessment.id || assessment._editorKey || index + 1,
    questions: (assessment.questions || []).map((question, questionIndex) => ({
      ...question,
      id: question.id || question._editorKey || questionIndex + 1,
      question_id: question.id || question._editorKey || questionIndex + 1,
      options: (question.options || []).map((option, optionIndex) => ({
        ...option,
        id: option.id || option._editorKey || optionIndex + 1,
        option_id: option.id || option._editorKey || optionIndex + 1,
      })),
    })),
  }))

  return <div className="topic-editor-student-preview">
    <LessonHero courseTitle={course.title} courseSlug={course.slug} lessonTitle={topic.title} duration={topic.estimated_read_time_minutes} introduction={topic.introduction} bookmarked={false} onToggleBookmark={() => setPreviewNotice('Bookmarks are disabled in preview.')} />
    {previewNotice && <p className="topic-editor-preview-notice">{previewNotice}</p>}
    <LearningTabs activeTab={activeTab} onChange={setActiveTab} />
    <div className="topic-editor-preview-panel" role="tabpanel">
      {activeTab === 'lesson' && <><LessonContent blocks={blocks} />{topic.learning_objectives && <section className="lesson-section lesson-objectives"><h2>Learning objectives</h2><p>{topic.learning_objectives}</p></section>}</>}
      {activeTab === 'examples' && <CodeExamplesPanel examples={examples} />}
      {activeTab === 'interview' && <InterviewPanel questions={interviews} />}
      {activeTab === 'exercises' && <PracticeExercisesPanel exercises={exercises} />}
      {activeTab === 'materials' && <MaterialsPanel materials={materials} downloadingId={null} onDownload={() => setPreviewNotice('Downloads are disabled in preview.')} />}
      {activeTab === 'quiz' && <AssessmentPanel assessments={assessments} attempt={null} answers={{}} questionIndex={0} result={null} guestMode onStart={() => setPreviewNotice('Assessment attempts are disabled in preview.')} onAnswer={() => {}} onQuestionChange={() => {}} onSubmit={() => {}} onRetry={() => {}} />}
    </div>
  </div>
}

export default function TopicVisualEditor({ course, module, topic, onPublicationChanged }) {
  const navigate = useNavigate()
  const jsonInput = useRef(null)
  const imageObjectUrls = useRef(new Set())
  const documentRef = useRef(null)
  const historyRef = useRef({ past: [], future: [] })
  const inlineEditRef = useRef(null)
  const [document, setDocument] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [publishing, setPublishing] = useState(false)
  const [dirty, setDirty] = useState(false)
  const [canUndo, setCanUndo] = useState(false)
  const [canRedo, setCanRedo] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [validationMessages, setValidationMessages] = useState([])
  const [toast, setToast] = useState('')
  const [blockSearch, setBlockSearch] = useState('')
  const [activeTab, setActiveTab] = useState('tutorial')
  const [selectedBlockKey, setSelectedBlockKey] = useState('')
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [blockLibraryOpen, setBlockLibraryOpen] = useState(false)
  const [previewOpen, setPreviewOpen] = useState(false)
  const [publishConfirmationOpen, setPublishConfirmationOpen] = useState(false)
  const [publishAcknowledged, setPublishAcknowledged] = useState(false)
  const [markdownOpen, setMarkdownOpen] = useState(false)
  const [markdownSource, setMarkdownSource] = useState('')
  const [markdownResult, setMarkdownResult] = useState(null)
  const [importWarnings, setImportWarnings] = useState([])
  const [jsonOpen, setJsonOpen] = useState(false)

  const loadDocument = useCallback(async () => {
    try {
      const [content, examples, interviews, exercises, materials, assessments, projects] = await Promise.all([
        adminService.cms.list(resourceApiNames.content_blocks, { topic: Number(topic.id) }),
        adminService.cms.list(resourceApiNames.code_examples, { topic: Number(topic.id) }),
        adminService.cms.list(resourceApiNames.interview_questions, { topic: Number(topic.id) }),
        adminService.cms.list(resourceApiNames.practice_exercises, { topic: Number(topic.id) }),
        adminService.cms.list(resourceApiNames.study_materials, { topic: Number(topic.id) }),
        adminService.cms.list(resourceApiNames.assessments, { topic: Number(topic.id) }),
        adminService.cms.list(resourceApiNames.projects, { course: Number(course.id), topic: Number(topic.id) }),
      ])
      const loadedDocument = makeDocument(topic, {
        content_blocks: rowsFromResponse(content),
        code_examples: rowsFromResponse(examples),
        interview_questions: rowsFromResponse(interviews),
        practice_exercises: rowsFromResponse(exercises),
        study_materials: rowsFromResponse(materials),
        assessments: rowsFromResponse(assessments),
        projects: rowsFromResponse(projects),
      })
      documentRef.current = loadedDocument
      historyRef.current = { past: [], future: [] }
      setCanUndo(false)
      setCanRedo(false)
      inlineEditRef.current = null
      setDocument(loadedDocument)
      setDirty(false)
      setSelectedBlockKey('')
      setLoadError('')
    } catch (error) {
      setLoadError(errorMessages(error).map((item) => item.message).join(' '))
    } finally {
      setLoading(false)
    }
  }, [course.id, topic])

  useEffect(() => {
    const timer = window.setTimeout(loadDocument, 0)
    return () => window.clearTimeout(timer)
  }, [loadDocument])

  useEffect(() => () => {
    imageObjectUrls.current.forEach((url) => URL.revokeObjectURL(url))
    imageObjectUrls.current.clear()
  }, [])

  function retryLoad() {
    setLoading(true)
    loadDocument()
  }

  useEffect(() => {
    if (!dirty) return undefined
    const warn = (event) => {
      event.preventDefault()
      event.returnValue = ''
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [dirty])

  const filteredBlocks = useMemo(() => {
    const term = blockSearch.trim().toLowerCase()
    return blockLibrary.filter((item) => !term || `${item.label} ${item.group}`.toLowerCase().includes(term))
  }, [blockSearch])

  function markDirty() {
    setDirty(true)
    setToast('')
  }

  function rememberDocument(previous) {
    const history = historyRef.current
    history.past.push(previous)
    if (history.past.length > 60) history.past.shift()
    history.future = []
    setCanUndo(history.past.length > 0)
    setCanRedo(false)
  }

  function beginInlineEdit(key) {
    if (inlineEditRef.current?.key === key) return
    if (inlineEditRef.current) flushInlineEdit()
    inlineEditRef.current = { key, baseline: documentRef.current }
  }

  function stageInlineEdit(update) {
    documentRef.current = update(documentRef.current)
    markDirty()
  }

  function flushInlineEdit() {
    const pending = inlineEditRef.current
    if (!pending) return
    if (pending.baseline !== documentRef.current) {
      rememberDocument(pending.baseline)
      setDocument(documentRef.current)
    }
    inlineEditRef.current = null
  }

  function commitDocument(update) {
    flushInlineEdit()
    const previous = documentRef.current
    const next = update(previous)
    if (next === previous) return
    rememberDocument(previous)
    documentRef.current = next
    setDocument(next)
    markDirty()
  }

  function undoDocument() {
    flushInlineEdit()
    const history = historyRef.current
    if (!history.past.length) return
    const previous = history.past.pop()
    history.future.push(documentRef.current)
    documentRef.current = previous
    setDocument(previous)
    setCanUndo(history.past.length > 0)
    setCanRedo(true)
    markDirty()
  }

  function redoDocument() {
    flushInlineEdit()
    const history = historyRef.current
    if (!history.future.length) return
    const next = history.future.pop()
    history.past.push(documentRef.current)
    documentRef.current = next
    setDocument(next)
    setCanUndo(true)
    setCanRedo(history.future.length > 0)
    markDirty()
  }

  function updateTopic(patch) {
    commitDocument((current) => ({ ...current, topic: { ...current.topic, ...patch } }))
  }

  function updateCollection(collection, key, patch) {
    commitDocument((current) => ({
      ...current,
      [collection]: current[collection].map((row) => row._editorKey === key ? { ...row, ...patch } : row),
    }))
  }

  function insertBlock(type, atIndex) {
    const created = createBlock(type)
    commitDocument((current) => {
      const selectedIndex = current.content_blocks.findIndex((row) => row._editorKey === selectedBlockKey)
      const insertAt = atIndex ?? (selectedIndex < 0 ? current.content_blocks.length : selectedIndex + 1)
      const next = [...current.content_blocks]
      next.splice(insertAt, 0, created)
      return {
        ...current,
        content_blocks: next.map((row, index) => ({ ...row, display_order: index + 1 })),
      }
    })
    setSelectedBlockKey(created._editorKey)
    window.setTimeout(() => window.document.querySelector(`[data-editing-block="${created._editorKey}"]`)?.focus(), 0)
  }

  function moveBlock(index, direction) {
    commitDocument((current) => ({ ...current, content_blocks: orderRows(current.content_blocks, index, direction) }))
  }

  function removeBlock(key) {
    const block = documentRef.current.content_blocks.find((row) => row._editorKey === key)
    if (block?.id && block.ever_published && !window.confirm('This published content block will be removed from the topic. Continue?')) return
    commitDocument((current) => ({
      ...current,
      content_blocks: current.content_blocks.filter((row) => row._editorKey !== key).map((row, index) => ({ ...row, display_order: index + 1 })),
    }))
    setSelectedBlockKey('')
  }

  function duplicateBlock(row) {
    const index = documentRef.current.content_blocks.findIndex((item) => item._editorKey === row._editorKey)
    let duplicate
    commitDocument((current) => {
      const next = [...current.content_blocks]
      duplicate = cloneAsNew(row, 'content_blocks')
      if (duplicate.image_preview_url) imageObjectUrls.current.add(duplicate.image_preview_url)
      next.splice(index + 1, 0, duplicate)
      return { ...current, content_blocks: next.map((item, rowIndex) => ({ ...item, display_order: rowIndex + 1 })) }
    })
    setSelectedBlockKey(duplicate._editorKey)
  }

  function addResource(collection) {
    commitDocument((current) => ({
      ...current,
      [collection]: [...current[collection], initialResource(collection, current[collection].length + 1)],
    }))
  }

  function updateResource(collection, key, patch) {
    updateCollection(collection, key, patch)
  }

  function moveResource(collection, index, direction) {
    commitDocument((current) => ({ ...current, [collection]: orderRows(current[collection], index, direction) }))
  }

  function removeResource(collection, key) {
    const row = documentRef.current[collection].find((item) => item._editorKey === key)
    if (row?.id && row.ever_published && !window.confirm('This published resource will be removed from the topic. Historical assessments are protected; other deleted content cannot be restored by this editor. Continue?')) return
    commitDocument((current) => ({
      ...current,
      [collection]: current[collection].filter((rowItem) => rowItem._editorKey !== key).map((rowItem, index) => ({ ...rowItem, display_order: index + 1 })),
    }))
  }

  function duplicateResource(collection, row) {
    const index = documentRef.current[collection].findIndex((item) => item._editorKey === row._editorKey)
    commitDocument((current) => {
      const next = [...current[collection]]
      next.splice(index + 1, 0, cloneAsNew(row, collection))
      return { ...current, [collection]: next.map((item, rowIndex) => ({ ...item, display_order: rowIndex + 1 })) }
    })
  }

  function stageTopicIntroduction(element) {
    beginInlineEdit('topic-introduction')
    stageInlineEdit((current) => ({
      ...current,
      topic: { ...current.topic, introduction: element.innerText },
    }))
  }

  function stageBlockContent(block, element) {
    beginInlineEdit(block._editorKey)
    const patch = patchFromEditableBlock(block, element)
    stageInlineEdit((current) => ({
      ...current,
      content_blocks: current.content_blocks.map((row) => row._editorKey === block._editorKey ? { ...row, ...patch } : row),
    }))
  }

  function commitInlineBlock(block, element) {
    stageBlockContent(block, element)
    flushInlineEdit()
  }

  function changeBlockType(block, type) {
    flushInlineEdit()
    const nextType = type
    const content = block.body || block.heading || ''
    const nextBlock = createBlock(nextType)
    if (nextType.startsWith('h')) nextBlock.heading = content
    else if (type === 'code') nextBlock.source_code = content
    else if (type === 'output') nextBlock.expected_output = content
    else nextBlock.body = content
    commitDocument((current) => ({
      ...current,
      content_blocks: current.content_blocks.map((row) => row._editorKey === block._editorKey
        ? { ...nextBlock, _editorKey: row._editorKey, id: row.id, ever_published: row.ever_published, is_published: row.is_published }
        : row),
    }))
  }

  function applyInlineFormat(command) {
    const surface = window.document.querySelector(`[data-editing-block="${selectedBlockKey}"]`)
    if (!surface) return
    surface.focus()
    if (command === 'link') {
      const input = window.prompt('Enter an absolute HTTP or HTTPS link URL.')
      if (!input) return
      try {
        const url = new URL(input)
        if (!['http:', 'https:'].includes(url.protocol)) throw new Error('Unsupported URL protocol.')
        window.document.execCommand('createLink', false, url.href)
      } catch {
        setToast('Use a valid HTTP or HTTPS link.')
      }
      return
    }
    window.document.execCommand(command, false)
  }

  function addTableRow(block) {
    const headers = block.structured_data?.headers || []
    const rows = block.structured_data?.rows || []
    updateCollection('content_blocks', block._editorKey, {
      structured_data: {
        ...(block.structured_data || {}),
        rows: [...rows, headers.map(() => '')],
      },
    })
  }

  function setImageUpload(block, file) {
    const previewUrl = file ? URL.createObjectURL(file) : ''
    if (previewUrl) imageObjectUrls.current.add(previewUrl)
    updateCollection('content_blocks', block._editorKey, {
      image_upload: file,
      image_preview_url: previewUrl,
    })
  }

  async function saveEntireTopic() {
    flushInlineEdit()
    setSaving(true)
    setValidationMessages([])
    try {
      const result = await adminService.cms.saveTopicEditor(course.id, module.id, topic.id, createMultipart(documentRef.current))
      const refreshedTopic = result.topic || result
      const normalized = makeDocument(refreshedTopic, Object.fromEntries(
        Object.keys(resourceApiNames).map((key) => [key, refreshedTopic[key] || []]),
      ))
      normalized.assessments = normalizeRows(refreshedTopic.assessments || [], 'assessments')
      imageObjectUrls.current.forEach((url) => URL.revokeObjectURL(url))
      imageObjectUrls.current.clear()
      documentRef.current = normalized
      historyRef.current = { past: [], future: [] }
      setCanUndo(false)
      setCanRedo(false)
      setDocument(normalized)
      setDirty(false)
      setToast('Entire topic saved. Changes remain drafts until reviewed and published.')
    } catch (error) {
      setValidationMessages(errorMessages(error))
    } finally {
      setSaving(false)
    }
  }

  async function validateDocument(candidate = documentRef.current) {
    const result = await adminService.cms.previewTopicEditor(course.id, module.id, topic.id, createMultipart(candidate))
    if (!result.valid) throw { data: result.errors || { detail: 'Topic validation failed.' } }
    return result
  }

  async function openPreview() {
    flushInlineEdit()
    setValidationMessages([])
    try {
      await validateDocument()
      setPreviewOpen(true)
    } catch (error) {
      setValidationMessages(errorMessages(error))
      setPreviewOpen(true)
    }
  }

  async function publishReviewed() {
    if (!publishAcknowledged || dirty) return
    const reviewed = {}
    for (const collection of Object.keys(resourceApiNames)) {
      reviewed[collection] = documentRef.current[collection]
        .filter((row) => collection === 'assessments'
          ? isAssessmentReadyForReview(row)
          : row.id && (!row.is_published || row.has_draft_changes))
        .map((row) => Number(row.id))
        .concat((documentRef.current.topic.pending_deletions?.[collection] || []).map(Number))
    }
    setPublishing(true)
    setValidationMessages([])
    try {
      const result = await adminService.cms.publishTopicEditor(course.id, module.id, topic.id, reviewed)
      const current = documentRef.current
      const publishedDocument = {
        ...current,
        topic: { ...current.topic, is_published: true, ever_published: true, has_draft_changes: false, pending_deletions: {} },
        ...Object.fromEntries(Object.keys(resourceApiNames).map((collection) => [
          collection,
          current[collection].map((row) => reviewed[collection]?.includes(Number(row.id))
            ? { ...row, is_published: true, ever_published: true, has_draft_changes: false }
            : row),
        ])),
        assessments: current.assessments.map((row) => reviewed.assessments.includes(Number(row.id))
          ? { ...row, is_published: true, ever_published: true, has_draft_changes: false }
          : row),
      }
      documentRef.current = publishedDocument
      historyRef.current = { past: [], future: [] }
      setCanUndo(false)
      setCanRedo(false)
      setDocument(publishedDocument)
      setPublishConfirmationOpen(false)
      setPublishAcknowledged(false)
      setToast(result.detail || 'Reviewed updates published.')
      await onPublicationChanged?.()
    } catch (error) {
      setValidationMessages(errorMessages(error))
    } finally {
      setPublishing(false)
    }
  }

  async function requestPublish() {
    flushInlineEdit()
    setValidationMessages([])
    try {
      await validateDocument(documentRef.current)
      setPublishAcknowledged(false)
      setPublishConfirmationOpen(true)
    } catch (error) {
      setValidationMessages(errorMessages(error))
    }
  }

  function exportJson() {
    const blob = new Blob([JSON.stringify(toPayload(documentRef.current), null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = window.document.createElement('a')
    link.href = url
    link.download = `${document.topic.slug || 'topic'}-content.json`
    link.click()
    URL.revokeObjectURL(url)
    setToast('Topic JSON exported.')
  }

  async function previewMarkdown() {
    const parsed = parseTopicMarkdown(markdownSource)
    setImportWarnings(parsed.warnings)
    if (parsed.errors.length) {
      setMarkdownResult({ valid: false, errors: parsed.errors })
      return
    }
    const candidate = {
      ...documentRef.current,
      content_blocks: parsed.blocks.map((row, index) => ({
        ...row,
        _editorKey: clientKey(),
        display_order: index + 1,
      })),
    }
    try {
      const result = await validateDocument(candidate)
      setMarkdownResult({ valid: true, counts: result.counts, candidate })
    } catch (error) {
      setMarkdownResult({ valid: false, errors: errorMessages(error).map((item) => `${item.path ? `${item.path}: ` : ''}${item.message}`) })
    }
  }

  function applyMarkdown() {
    if (!markdownResult?.valid) return
    commitDocument(() => markdownResult.candidate)
    setMarkdownOpen(false)
    setMarkdownResult(null)
    setToast('Tutorial imported into the editor. Save the entire topic to persist it.')
  }

  async function importJsonFile(file) {
    if (!file) return
    try {
      const parsed = JSON.parse(await file.text())
      const candidate = normalizeImportedDocument(parsed, documentRef.current.topic)
      const result = await validateDocument(candidate)
      if (!result.valid) throw { data: result.errors }
      flushInlineEdit()
      rememberDocument(documentRef.current)
      documentRef.current = candidate
      historyRef.current.future = []
      setDocument(candidate)
      setDirty(true)
      setJsonOpen(false)
      setValidationMessages([])
      setToast('Complete topic JSON imported and validated. Save the entire topic to persist it.')
    } catch (error) {
      setValidationMessages(error instanceof SyntaxError
        ? [{ path: 'JSON', message: `Invalid JSON: ${error.message}` }]
        : errorMessages(error))
      setJsonOpen(true)
    } finally {
      if (jsonInput.current) jsonInput.current.value = ''
    }
  }

  function navigateAway(path) {
    if (dirty && !window.confirm('You have unsaved topic changes. Leave without saving?')) return
    navigate(path)
  }

  function focusValidation(item) {
    const match = item.path.match(/topic\.(content_blocks|code_examples|interview_questions|practice_exercises|study_materials|assessments|projects)(?:\[(\d+)\])?/)
    if (match) {
      const collection = match[1]
      if (collection === 'content_blocks') {
        setActiveTab('tutorial')
        const index = Number(match[2] || 0)
        window.setTimeout(() => window.document.querySelector(`[data-block-index="${index}"]`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }), 0)
      } else {
        setActiveTab(collection)
        const index = Number(match[2] || 0)
        window.setTimeout(() => window.document.querySelector(`[data-resource-index="${index}"]`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }), 0)
      }
    } else {
      window.document.querySelector('.topic-editor-title')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }

  if (loading) return <div className="admin-studio-page"><div className="admin-skeleton" /></div>
  if (loadError || !document) return <div className="admin-studio-page"><div className="admin-alert" role="alert">{loadError || 'Topic data could not be loaded.'}<button type="button" className="button button-outline" onClick={retryLoad}>Retry</button></div></div>

  const backPath = `/admin-dashboard/courses/${course.id}`
  const activeResource = activeTab === 'tutorial' ? null : activeTab
  const resourceDefinition = resourceTabs.find((item) => item.key === activeResource)
  const draftReviewCount = Object.keys(resourceApiNames).reduce((total, collection) => (
    total
      + document[collection].filter((row) => collection === 'assessments'
        ? isAssessmentReadyForReview(row)
        : row.id && (!row.is_published || row.has_draft_changes)).length
      + (document.topic.pending_deletions?.[collection] || []).length
  ), 0)
  const optionalAssessmentsLeftDraft = document.assessments.filter((assessment) => (
    assessment.id
    && !assessment.is_required
    && (!assessment.is_published || assessment.has_draft_changes)
    && !assessmentHasValidQuestions(assessment)
  )).length
  const hasUnexpectedError = validationMessages.some((item) => item.unexpected)
  const selectedBlock = document.content_blocks.find((row) => row._editorKey === selectedBlockKey)
  const selectedStyle = selectedBlock
    ? getEditorType(selectedBlock) === 'heading'
      ? `h${Math.min(3, Math.max(1, Number(selectedBlock.structured_data?.heading_level) || 2))}`
      : getEditorType(selectedBlock)
    : ''

  return <section className="topic-visual-editor">
    <header className="topic-editor-header">
      <button type="button" className="topic-editor-back" onClick={() => navigateAway(backPath)}><ArrowLeft size={16} /><span>Back</span></button>
      <div className="topic-editor-title-wrap">
        <input className="topic-editor-title" value={document.topic.title} aria-label="Topic title" onChange={(event) => updateTopic({ title: event.target.value })} />
        <span className={`topic-editor-status ${document.topic.is_published ? 'published' : 'draft'}`}>{document.topic.has_draft_changes ? 'Draft changes' : document.topic.is_published ? 'Published' : 'Draft'}</span>
        <span className="topic-editor-save-state">{dirty ? 'Unsaved changes' : 'Saved'}</span>
      </div>
      <div className="topic-editor-actions">
        <button type="button" className="button button-outline topic-editor-paste-action" onClick={() => { setMarkdownSource(''); setMarkdownResult(null); setMarkdownOpen(true) }}><Upload size={15} /> Paste Complete Content</button>
        <button type="button" className="button button-outline" onClick={openPreview}><Eye size={15} /> Preview</button>
        <button type="button" className={`button button-outline ${settingsOpen ? 'active' : ''}`} aria-expanded={settingsOpen} onClick={() => setSettingsOpen((open) => !open)}><Settings2 size={15} /> Settings</button>
        <details className="topic-editor-more">
          <summary aria-label="More topic actions"><MoreHorizontal size={17} /></summary>
          <div className="topic-editor-more-menu">
            <button type="button" onClick={exportJson}><Download size={15} /> Export JSON</button>
            <button type="button" onClick={() => setJsonOpen(true)}><FileJson size={15} /> Import JSON</button>
          </div>
        </details>
        <button type="button" className="button button-primary" disabled={saving || !dirty} onClick={saveEntireTopic}>{saving ? 'Saving…' : <><Save size={15} /> Save Entire Topic</>}</button>
        <button type="button" className="button button-publish" disabled={publishing || dirty} onClick={requestPublish}>{publishing ? 'Publishing…' : <><Send size={15} /> Publish Updates</>}</button>
      </div>
    </header>

    {validationMessages.length > 0 && <section className="topic-editor-validation" role="alert"><header><TriangleAlert size={18} /><strong>{hasUnexpectedError ? 'Unexpected server error' : 'Resolve these validation issues'}</strong><button type="button" aria-label="Dismiss validation errors" onClick={() => setValidationMessages([])}><X size={16} /></button></header><ul>{validationMessages.map((item, index) => <li key={`${item.path}-${index}`}>{item.unexpected ? <span>{item.message}</span> : <button type="button" onClick={() => focusValidation(item)}>{item.path && <strong>{item.path}: </strong>}{item.message}</button>}</li>)}</ul></section>}
    {toast && <div className="topic-editor-toast" role="status">{toast}</div>}

    {settingsOpen && <section className="topic-editor-settings" aria-label="Topic settings">
      <header><div><span className="eyebrow">TOPIC SETTINGS</span><p>Metadata and assessment behavior</p></div><button type="button" className="topic-editor-icon-button" aria-label="Close settings" onClick={() => setSettingsOpen(false)}><X size={16} /></button></header>
      <div className="topic-editor-metadata">
        <Field label="Topic slug" value={document.topic.slug} onChange={(value) => updateTopic({ slug: value })} />
        <Field label="Estimated reading time (minutes)" value={document.topic.estimated_read_time_minutes} type="number" onChange={(value) => updateTopic({ estimated_read_time_minutes: value })} />
        <Field label="Assessment required" type="checkbox" value={document.topic.requires_assessment} onChange={(value) => updateTopic({ requires_assessment: value })} />
        <Field label="Learning objectives" value={document.topic.learning_objectives} multiline rows={3} onChange={(value) => updateTopic({ learning_objectives: value })} />
      </div>
    </section>}

    <nav className="topic-editor-tabs" aria-label="Topic resources">
      <button type="button" className={activeTab === 'tutorial' ? 'active' : ''} onClick={() => setActiveTab('tutorial')}><BookOpen size={15} /> Tutorial <span>{document.content_blocks.length}</span></button>
      {resourceTabs.map((item) => <button type="button" className={activeTab === item.key ? 'active' : ''} key={item.key} onClick={() => setActiveTab(item.key)}>{item.label}<span>{document[item.key].length}</span></button>)}
    </nav>

    {activeTab === 'tutorial'
      ? <div className="topic-editor-workspace">
        <main className="topic-editor-document">
          <div className="topic-editor-format-toolbar" aria-label="Text formatting">
            <select aria-label="Block style" value={selectedStyle} disabled={!selectedBlock} onChange={(event) => selectedBlock && changeBlockType(selectedBlock, event.target.value)}>
              <option value="" disabled>Block style</option>
              <option value="h1">Heading 1</option><option value="h2">Heading 2</option><option value="h3">Heading 3</option>
              <option value="paragraph">Paragraph</option><option value="rich_text">Rich text</option><option value="quote">Quote</option>
              <option value="bullet_list">Bulleted list</option><option value="numbered_list">Numbered list</option>
              <option value="code">Code</option><option value="info">Information callout</option><option value="warning">Warning callout</option><option value="success">Success callout</option>
            </select>
            <span className="topic-editor-toolbar-divider" />
            <button type="button" title="Bold" aria-label="Bold" disabled={!selectedBlock} onMouseDown={(event) => event.preventDefault()} onClick={() => applyInlineFormat('bold')}><Bold size={16} /></button>
            <button type="button" title="Italic" aria-label="Italic" disabled={!selectedBlock} onMouseDown={(event) => event.preventDefault()} onClick={() => applyInlineFormat('italic')}><Italic size={16} /></button>
            <button type="button" title="Bulleted list" aria-label="Bulleted list" disabled={!selectedBlock} onMouseDown={(event) => event.preventDefault()} onClick={() => applyInlineFormat('insertUnorderedList')}><List size={16} /></button>
            <button type="button" title="Numbered list" aria-label="Numbered list" disabled={!selectedBlock} onMouseDown={(event) => event.preventDefault()} onClick={() => applyInlineFormat('insertOrderedList')}><ListOrdered size={16} /></button>
            <button type="button" title="Insert link" aria-label="Insert link" disabled={!selectedBlock} onMouseDown={(event) => event.preventDefault()} onClick={() => applyInlineFormat('link')}><Link2 size={16} /></button>
            <button type="button" title="Insert table" aria-label="Insert table" onClick={() => insertBlock('table')}><Table2 size={16} /></button>
            <button type="button" title="Insert image" aria-label="Insert image" onClick={() => insertBlock('image')}><Image size={16} /></button>
            <button type="button" title="Insert code" aria-label="Insert code" onClick={() => insertBlock('code')}><Code2 size={16} /></button>
            <span className="topic-editor-toolbar-spacer" />
            <button type="button" title="Undo" aria-label="Undo" disabled={!canUndo} onClick={undoDocument}><Undo2 size={16} /></button>
            <button type="button" title="Redo" aria-label="Redo" disabled={!canRedo} onClick={redoDocument}><Redo2 size={16} /></button>
            <button type="button" className={blockLibraryOpen ? 'active' : ''} aria-expanded={blockLibraryOpen} onClick={() => setBlockLibraryOpen((open) => !open)}><Plus size={16} /> Blocks</button>
          </div>

          {blockLibraryOpen && <aside className="topic-editor-library">
            <label className="topic-editor-search"><Search size={16} /><input type="search" value={blockSearch} onChange={(event) => setBlockSearch(event.target.value)} placeholder="Find a block" /></label>
            <div className="topic-editor-library-list">{filteredBlocks.map(({ type, label, Icon }) => <button type="button" key={type} onClick={() => insertBlock(type)}><Icon size={16} /><span>{label}</span><Plus size={14} /></button>)}</div>
          </aside>}

          <article className="topic-editor-page">
            <div className="topic-editor-page-heading"><span>{course.title}</span><span>TOPIC DOCUMENT</span></div>
            <div className="topic-editor-introduction" contentEditable suppressContentEditableWarning role="textbox" aria-label="Topic introduction" data-placeholder="Write a short introduction…" onFocus={() => beginInlineEdit('topic-introduction')} onInput={(event) => stageTopicIntroduction(event.currentTarget)} onBlur={(event) => {
              beginInlineEdit('topic-introduction')
              stageTopicIntroduction(event.currentTarget)
              flushInlineEdit()
            }}>{document.topic.introduction}</div>

            <div className="topic-editor-block-list">
              {!document.content_blocks.length && <div className="topic-editor-empty"><BookOpen size={28} /><h3>Your topic starts here</h3><p>Start writing, add a block, or paste a complete tutorial.</p></div>}
              {document.content_blocks.map((block, index) => {
                const editorType = getEditorType(block)
                const headingType = `h${Math.min(3, Math.max(1, Number(block.structured_data?.heading_level) || 2))}`
                const definition = blockLibrary.find((item) => item.type === (editorType === 'heading' ? headingType : editorType)) || blockLibrary.find((item) => item.type === 'paragraph')
                const Icon = definition?.Icon || FileText
                const editable = !['code', 'output', 'image', 'attachment', 'divider'].includes(editorType)
                const blockSelected = selectedBlockKey === block._editorKey
                return <div className="topic-editor-block-group" key={block._editorKey || block.id || index}>
                  <article className={`topic-editor-block ${blockSelected ? 'selected' : ''}`} data-block-index={index} onClick={() => setSelectedBlockKey(block._editorKey)} onFocus={() => setSelectedBlockKey(block._editorKey)}>
                    {blockSelected && <header className="topic-editor-block-toolbar">
                      <span className="topic-editor-block-kind"><Icon size={15} />{definition?.label || block.block_type}</span>
                      {block.id && <span className={`topic-editor-published ${block.has_draft_changes || !block.is_published ? 'unpublished' : ''}`}>{block.has_draft_changes ? 'Draft changes' : block.is_published ? 'Published' : 'Draft'}</span>}
                      <div className="topic-editor-inline-actions">
                        <button type="button" onClick={() => moveBlock(index, -1)} disabled={index === 0} aria-label="Move block up"><ArrowUp size={15} /></button>
                        <button type="button" onClick={() => moveBlock(index, 1)} disabled={index === document.content_blocks.length - 1} aria-label="Move block down"><ArrowDown size={15} /></button>
                        <button type="button" onClick={() => duplicateBlock(block)} aria-label="Duplicate block"><Copy size={15} /></button>
                        <button type="button" className="danger" onClick={() => removeBlock(block._editorKey)} aria-label="Delete block"><Trash2 size={15} /></button>
                      </div>
                    </header>}
                    {editable && <div className={`topic-editor-editable topic-editor-editable-${editorType}`} contentEditable suppressContentEditableWarning role="textbox" aria-label={`Edit ${definition?.label || 'content block'}`} data-editing-block={block._editorKey} dangerouslySetInnerHTML={{ __html: editableBlockHtml(block) }} onFocus={() => { setSelectedBlockKey(block._editorKey); beginInlineEdit(block._editorKey) }} onInput={(event) => stageBlockContent(block, event.currentTarget)} onBlur={(event) => commitInlineBlock(block, event.currentTarget)} />}
                    {editorType === 'code' && <div className="topic-editor-special-block">
                      <Field label="Language" value={block.programming_language} onChange={(value) => updateCollection('content_blocks', block._editorKey, { programming_language: value })} />
                      <CodeBlock code={block.source_code || ''} language={block.programming_language || 'text'} label={`Example.${(block.programming_language || 'txt').toLowerCase()}`} />
                      <details><summary>Edit code</summary><textarea className="topic-editor-code-input" aria-label="Edit source code" value={block.source_code || ''} onChange={(event) => updateCollection('content_blocks', block._editorKey, { source_code: event.target.value })} /></details>
                    </div>}
                    {editorType === 'output' && <div className="topic-editor-special-block"><label className="topic-editor-field"><span>Program output</span><textarea className="topic-editor-output-input" value={block.expected_output || ''} onChange={(event) => updateCollection('content_blocks', block._editorKey, { expected_output: event.target.value })} /></label><pre className="topic-editor-output-preview">{block.expected_output || 'Output will appear here.'}</pre></div>}
                    {editorType === 'image' && <div className="topic-editor-special-block">
                      {(block.image_preview_url || block.image_url || block.structured_data?.url) && <img className="topic-editor-image-preview" src={block.image_preview_url || block.image_url || block.structured_data?.url} alt={block.image_alt_text || ''} />}
                      <div className="topic-editor-resource-fields">
                        <Field label="Image alt text" value={block.image_alt_text} onChange={(value) => updateCollection('content_blocks', block._editorKey, { image_alt_text: value })} />
                        <Field label="Image URL" value={block.structured_data?.url || ''} onChange={(value) => updateCollection('content_blocks', block._editorKey, { structured_data: { ...(block.structured_data || {}), url: value } })} />
                        <label className="topic-editor-field wide"><span>Upload image</span><input type="file" accept="image/*" onChange={(event) => setImageUpload(block, event.target.files?.[0])} /></label>
                      </div>
                    </div>}
                    {editorType === 'attachment' && <div className="topic-editor-special-block"><Field label="Attachment title" value={block.structured_data?.title || block.body} onChange={(value) => updateCollection('content_blocks', block._editorKey, { body: value, structured_data: { ...(block.structured_data || {}), title: value } })} /><Field label="Attachment URL" value={block.structured_data?.url || ''} onChange={(value) => updateCollection('content_blocks', block._editorKey, { structured_data: { ...(block.structured_data || {}), url: value } })} /></div>}
                    {editorType === 'divider' && <hr className="topic-editor-divider" />}
                    {editorType === 'table' && blockSelected && <button type="button" className="topic-editor-add-row" onClick={() => addTableRow(block)}><Plus size={14} /> Add row</button>}
                  </article>
                  <button type="button" className="topic-editor-insert-between" aria-label={`Insert block after ${index + 1}`} onClick={() => insertBlock('paragraph', index + 1)}><Plus size={15} /></button>
                </div>
              })}
            </div>
          </article>
        </main>
      </div>
      : <section className="topic-editor-resource-workspace">
        <div className="topic-editor-resource-heading"><div><h2>{resourceDefinition?.label}</h2><p>Keep this topic’s learning resources together in one workspace.</p></div><button type="button" className="button button-primary" onClick={() => addResource(activeResource)}><Plus size={15} /> Add {activeResource === 'assessments' ? 'assessment' : activeResource === 'projects' ? 'project' : 'resource'}</button></div>
        <div className="topic-editor-resource-list">{document[activeResource].map((row, index) => <article className="topic-editor-resource-card" data-resource-index={index} key={row._editorKey || row.id || index}>
          <header><strong>{activeResource === 'assessments' ? row.title || `Assessment ${index + 1}` : row.title || row.question || `Resource ${index + 1}`}{row.id && <small className={row.has_draft_changes || !row.is_published ? 'draft' : 'published'}>{row.has_draft_changes ? 'Draft changes' : row.is_published ? 'Published' : 'Draft'}</small>}</strong><div className="topic-editor-inline-actions">
            <button type="button" disabled={index === 0} onClick={() => moveResource(activeResource, index, -1)} aria-label="Move resource up"><ArrowUp size={15} /></button>
            <button type="button" disabled={index === document[activeResource].length - 1} onClick={() => moveResource(activeResource, index, 1)} aria-label="Move resource down"><ArrowDown size={15} /></button>
            <button type="button" onClick={() => duplicateResource(activeResource, row)} aria-label="Duplicate resource"><Copy size={15} /></button>
            <button type="button" className="danger" onClick={() => removeResource(activeResource, row._editorKey)} aria-label="Delete resource"><Trash2 size={15} /></button>
          </div></header>
          <ResourceForm collection={activeResource} row={row} onChange={(patch) => updateResource(activeResource, row._editorKey, patch)} />
        </article>)}
        {!document[activeResource].length && <div className="topic-editor-empty"><FileText size={25} /><h3>No {resourceDefinition?.label.toLowerCase()} yet</h3><p>Add a resource and save the complete topic once.</p></div>}
        </div>
      </section>}

    {markdownOpen && <div className="topic-editor-modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setMarkdownOpen(false) }}><section className="topic-editor-modal" role="dialog" aria-modal="true" aria-labelledby="markdown-title">
      <header><div><span className="eyebrow">MARKDOWN IMPORT</span><h2 id="markdown-title">Paste Complete Content</h2><p>Headings, paragraphs, lists, tables, quotes and fenced code become editable blocks.</p></div><button type="button" aria-label="Close import dialog" onClick={() => setMarkdownOpen(false)}><X size={18} /></button></header>
      <textarea className="topic-editor-markdown-input" value={markdownSource} onChange={(event) => { setMarkdownSource(event.target.value); setMarkdownResult(null) }} placeholder={'# Topic title\n\nWrite a complete tutorial here.\n\n```python\nprint("Hello")\n```'} aria-label="Paste Markdown tutorial" />
      {importWarnings.length > 0 && <div className="topic-editor-import-warning"><strong>Import notes</strong><ul>{importWarnings.map((warning, index) => <li key={`${warning}-${index}`}>{warning}</li>)}</ul></div>}
      {markdownResult && <div className={`topic-editor-import-result ${markdownResult.valid ? 'valid' : 'invalid'}`}><strong>{markdownResult.valid ? 'Content validated' : 'Import could not be applied'}</strong>{markdownResult.valid ? <><p>{markdownResult.counts?.content_blocks} tutorial blocks are ready. Existing tutorial blocks will be replaced; other resources remain unchanged.</p><div className="topic-editor-import-preview"><LessonContent blocks={markdownResult.candidate.content_blocks.map((block, index) => ({ ...block, id: block._editorKey || index + 1 }))} /></div></> : <ul>{markdownResult.errors.map((error, index) => <li key={`${error}-${index}`}>{error}</li>)}</ul>}</div>}
      <footer><button type="button" className="button button-outline" onClick={() => setMarkdownOpen(false)}>Cancel</button><button type="button" className="button button-outline" disabled={!markdownSource.trim()} onClick={previewMarkdown}>Preview import</button>{markdownResult?.valid && <button type="button" className="button button-primary" onClick={applyMarkdown}>Use imported content</button>}</footer>
    </section></div>}

    {jsonOpen && <div className="topic-editor-modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setJsonOpen(false) }}><section className="topic-editor-modal topic-editor-json-modal" role="dialog" aria-modal="true" aria-labelledby="json-title">
      <header><div><span className="eyebrow">COMPLETE TOPIC DOCUMENT</span><h2 id="json-title">Import topic JSON</h2><p>Import validates the full schema before replacing the editor state. Save after review.</p></div><button type="button" aria-label="Close JSON import dialog" onClick={() => setJsonOpen(false)}><X size={18} /></button></header>
      <div className="topic-editor-import-warning"><strong>Media note</strong><p>Images or files from another topic must be uploaded again unless the document contains a valid external HTTP(S) URL. Imported resources remain drafts.</p></div>
      <label className="topic-editor-json-file"><FileJson size={22} /><span>Select exported topic JSON</span><input ref={jsonInput} type="file" accept=".json,application/json" onChange={(event) => importJsonFile(event.target.files?.[0])} /></label>
      {validationMessages.length > 0 && <ul className="topic-editor-modal-errors">{validationMessages.map((item, index) => <li key={`${item.path}-${index}`}>{item.unexpected ? item.message : <>{item.path && <strong>{item.path}: </strong>}{item.message}</>}</li>)}</ul>}
      <footer><button type="button" className="button button-outline" onClick={() => setJsonOpen(false)}>Close</button></footer>
    </section></div>}

    {publishConfirmationOpen && <div className="topic-editor-modal-backdrop"><section className="topic-editor-modal topic-editor-publish-dialog" role="dialog" aria-modal="true" aria-labelledby="publish-title">
      <header><div><span className="eyebrow">TOPIC REVIEW</span><h2 id="publish-title">Publish reviewed updates?</h2><p>This publishes the topic and {draftReviewCount} saved resource change{draftReviewCount === 1 ? '' : 's'} after server validation. Existing published content is preserved until this confirmation.{optionalAssessmentsLeftDraft > 0 && ` ${optionalAssessmentsLeftDraft} optional assessment${optionalAssessmentsLeftDraft === 1 ? '' : 's'} will remain draft until they contain valid questions.`}</p></div><button type="button" aria-label="Close publish confirmation" onClick={() => setPublishConfirmationOpen(false)}><X size={18} /></button></header>
      <label className="topic-editor-review-confirm"><input type="checkbox" checked={publishAcknowledged} onChange={(event) => setPublishAcknowledged(event.target.checked)} /><span>I reviewed these saved changes and confirm they are ready for students.</span></label>
      {validationMessages.length > 0 && <ul className="topic-editor-modal-errors">{validationMessages.map((item, index) => <li key={`${item.path}-${index}`}>{item.unexpected ? item.message : <>{item.path && <strong>{item.path}: </strong>}{item.message}</>}</li>)}</ul>}
      <footer><button type="button" className="button button-outline" onClick={() => setPublishConfirmationOpen(false)}>Cancel</button><button type="button" className="button button-publish" disabled={!publishAcknowledged || publishing} onClick={publishReviewed}>{publishing ? 'Publishing…' : 'Confirm and Publish'}</button></footer>
    </section></div>}

    {previewOpen && <div className="topic-editor-preview-overlay"><header><div><span className="eyebrow">STUDENT VIEW PREVIEW</span><h2>{document.topic.title}</h2><p>Uses the same learning components. Assessment attempts and downloads are disabled.</p></div><button type="button" className="button button-outline" onClick={() => setPreviewOpen(false)}><X size={16} /> Close preview</button></header><div className="topic-editor-preview-content"><StudentPreview document={document} course={course} /></div></div>}
  </section>
}
