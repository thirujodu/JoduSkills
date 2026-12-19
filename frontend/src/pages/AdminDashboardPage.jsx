import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import ReactQuill from 'react-quill-new'
import 'react-quill-new/dist/quill.snow.css'
import { createPortal } from 'react-dom'
import { Link, Navigate, useLocation, useMatch, useNavigate, useSearchParams } from 'react-router-dom'
import {
  Archive, ArchiveRestore, BarChart3, BookOpen, Boxes, ChevronDown, ChevronRight,
  ClipboardCheck, Copy, Download, Eye, EyeOff, FileJson, FileText,
  ArrowLeft, FolderTree, GraduationCap, LayoutDashboard, Menu, MonitorCog,
  Pencil, Search, Send, Trash2, Upload, Users, X, ArrowDown, ArrowUp, Plus,
} from 'lucide-react'
import useAuth from '../hooks/useAuth'
import { adminService } from '../services/api'
import { dashboardPathForRole } from '../utils/roleNavigation'
import AssessmentManager from '../components/admin/AssessmentManager'
import CourseMiniProjectsSection from '../components/admin/CourseMiniProjectsSection'
import TopicVisualEditor from '../components/admin/TopicVisualEditor'
import '../styles/admin-cms.css'

const sections = [
  { id: 'overview', label: 'Dashboard', Icon: LayoutDashboard },
  { id: 'categories', label: 'Categories', Icon: Boxes },
  { id: 'courses', label: 'Courses', Icon: BookOpen },
  { id: 'students', label: 'Students', Icon: Users },
  { id: 'internships', label: 'Internships', Icon: GraduationCap },
  { id: 'enrollments', label: 'Enrollments', Icon: ClipboardCheck },
  { id: 'mentors', label: 'Mentors', Icon: Users },
  { id: 'payments', label: 'Payments', Icon: BarChart3 },
  { id: 'certificates', label: 'Certificates', Icon: FileText },
  { id: 'audit', label: 'Audit Logs', Icon: MonitorCog },
]

const EMPTY_PARAMS = Object.freeze({})

function listItems(data) {
  return Array.isArray(data) ? data : data?.results || []
}

function formatValue(value) {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'boolean') return value ? 'Yes' : 'No'
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

const columnLabels = {
  thumbnail_url: 'Thumbnail',
  title: 'Title',
  category_name: 'Category',
  module_count: 'Modules',
  topic_count: 'Topics',
  updated_at: 'Last updated',
  is_published: 'Publication status',
  display_order: 'Order',
}

function formatColumnLabel(column, labels = {}) {
  return labels[column] || columnLabels[column] || column.replaceAll('_', ' ')
}

function downloadJsonFile(filename, payload) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  anchor.click()
  URL.revokeObjectURL(url)
}

function Toast({ message, tone = 'success' }) {
  if (!message) return null
  return <div className={`admin-toast ${tone}`} role="status">{message}</div>
}

const BULK_TOPIC_CATEGORIES = [
  ['new', 'New topics'],
  ['existing', 'Existing topics'],
  ['repeated', 'Repeated entries'],
  ['invalid', 'Invalid entries'],
]

function BulkAddTopicsPanel({ courseId, moduleId, disabled, defaultOpen = false, onComplete }) {
  const [text, setText] = useState('')
  const [preview, setPreview] = useState(null)
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const titles = useMemo(
    () => text.split(/\r?\n/).filter((value) => value.trim()),
    [text],
  )
  const limitExceeded = titles.length > 50

  function updateText(value) {
    setText(value)
    setPreview(null)
    setResult(null)
    setError('')
  }

  async function loadPreview() {
    if (!titles.length || limitExceeded || disabled) return
    setBusy(true)
    setError('')
    try {
      const data = moduleId
        ? await adminService.cms.previewTopics(Number(courseId), Number(moduleId), titles)
        : await adminService.cms.previewTopics(Number(courseId), titles)
      setPreview(data)
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  async function createNewTopics() {
    if (!preview || !titles.length || disabled) return
    setBusy(true)
    setError('')
    try {
      const data = moduleId
        ? await adminService.cms.createTopics(Number(courseId), Number(moduleId), titles)
        : await adminService.cms.createTopics(Number(courseId), titles)
      setResult(data)
      setPreview(null)
      if (data.created_count > 0) setText('')
      await onComplete?.(data)
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  return <details className="admin-studio-bulk" open={defaultOpen}>
    <summary>Bulk add topics</summary>
    <p>Paste one topic name per line. Recognized numbering (for example, “21. Dictionaries”) is removed. Preview detects course-wide title and slug matches; new topics are created as drafts.</p>
    <textarea value={text} onChange={(event) => updateText(event.target.value)} rows={4} aria-label="Topic names, one per line" placeholder={'Topic name\nAnother topic'} />
    <div><span>{titles.length} / 50 topics</span>{limitExceeded && <span className="admin-field-error">A single bulk request can contain at most 50 topic names.</span>}</div>
    <div className="admin-bulk-topic-actions">
      <button type="button" className="button button-outline" disabled={!titles.length || limitExceeded || disabled || busy} onClick={loadPreview}>{busy ? 'Working…' : 'Preview topics'}</button>
      {preview && <button type="button" className="button button-primary" disabled={disabled || busy} onClick={createNewTopics}>{busy ? 'Adding…' : 'Skip duplicates and add new topics'}</button>}
    </div>
    {error && <p className="admin-field-error" role="alert">{error}</p>}
    {preview && <div className="admin-bulk-topic-preview" aria-label="Bulk topic preview">
      <strong>Review before adding</strong>
      {BULK_TOPIC_CATEGORIES.map(([key, label]) => {
        const entries = preview.entries.filter((entry) => entry.status === key)
        return <section key={key}>
          <h3>{label} <span>({preview.counts[key] || 0})</span></h3>
          {entries.length
            ? <ul>{entries.map((entry) => <li key={entry.line}>
              <span>{entry.title || String(entry.input ?? '') || `Entry ${entry.line}`}</span>
              {entry.reason && <small>{entry.reason}</small>}
            </li>)}</ul>
            : <p>None</p>}
        </section>
      })}
    </div>}
    {result && <p className="admin-bulk-topic-result" role="status">
      Created {result.created_count ?? result.count ?? 0}, skipped {result.skipped_count ?? 0}, failed {result.failed_count ?? 0}.
    </p>}
  </details>
}

function PublicationIssues({ issues }) {
  if (!issues?.length) return null
  return <div className="admin-alert" role="alert">
    <strong>Publication needs attention:</strong>
    <ul>{issues.map((issue, index) => <li key={`${issue.href}-${issue.message}-${index}`}>
      {issue.message} <Link to={issue.href}>{issue.location || 'Open curriculum item'}</Link>
    </li>)}</ul>
  </div>
}

function StatusBadge({ value }) {
  return <span className={`admin-status status-${String(value).toLowerCase()}`}>{String(value || '—').replaceAll('_', ' ')}</span>
}

function PageHeader({ eyebrow, title, description, action }) {
  return <header className="admin-page-header"><div><span className="eyebrow">{eyebrow}</span><h1>{title}</h1><p>{description}</p></div>{action}</header>
}

function DataTable({ columns, rows, onEdit, onDelete, onMove, onTogglePublication, renderActions, renderCell, labels, empty = 'No records found.' }) {
  if (!rows.length) return <div className="admin-empty"><BookOpen size={26} /><h2>{empty}</h2></div>
  return <div className="admin-table-wrap"><table className="admin-table"><thead><tr>{columns.map((column) => <th key={column}>{formatColumnLabel(column, labels)}</th>)}<th>Actions</th></tr></thead><tbody>{rows.map((row, index) => <tr key={row.id}>{columns.map((column) => <td key={column}>{renderCell ? renderCell(row, column) : column === 'status' ? <StatusBadge value={row[column]} /> : formatValue(row[column])}</td>)}<td>{renderActions ? renderActions(row) : <div className="admin-row-actions">{onMove && <><button type="button" disabled={index === 0} aria-label={`Move ${row.title || row.id} up`} onClick={() => onMove(index, -1)}><ArrowUp size={14} /></button><button type="button" disabled={index === rows.length - 1} aria-label={`Move ${row.title || row.id} down`} onClick={() => onMove(index, 1)}><ArrowDown size={14} /></button></>}{onEdit && <button type="button" onClick={() => onEdit(row)}>Edit</button>}{onTogglePublication && <button type="button" onClick={() => onTogglePublication(row)}>{row.is_published ? 'Unpublish' : 'Publish'}</button>}{onDelete && <button type="button" className="danger" onClick={() => onDelete(row)}>Delete</button>}</div>}</td></tr>)}</tbody></table></div>
}

function CourseActionsMenu({ course, isAdmin, onEdit, onManageCurriculum, onPreview, onAction, onExport, onDelete }) {
  const triggerRef = useRef(null)
  const panelRef = useRef(null)
  const [position, setPosition] = useState(null)
  const actions = [
    { label: 'Edit Course Details', Icon: Pencil, run: onEdit },
    { label: 'Open Course', Icon: FolderTree, run: onManageCurriculum },
    { label: 'Preview', Icon: Eye, run: onPreview },
    course.status === 'DRAFT' && { label: 'List as Coming Soon', Icon: Eye, run: () => onAction(course, 'coming-soon') },
    ['DRAFT', 'COMING_SOON'].includes(course.status) && { label: 'Publish', Icon: Send, run: () => onAction(course, 'publish') },
    course.status === 'COMING_SOON' && { label: 'Return to Draft', Icon: EyeOff, run: () => onAction(course, 'draft') },
    course.status === 'PUBLISHED' && { label: 'Unpublish', Icon: EyeOff, run: () => onAction(course, 'unpublish') },
    course.status !== 'ARCHIVED' && { label: 'Archive', Icon: Archive, run: () => onAction(course, 'archive') },
    course.status === 'ARCHIVED' && { label: 'Restore', Icon: ArchiveRestore, run: () => onAction(course, 'restore') },
    { label: 'Duplicate', Icon: Copy, run: () => onAction(course, 'duplicate') },
    { label: 'Export JSON', Icon: Download, run: onExport },
    isAdmin && {
      label: 'Delete',
      Icon: Trash2,
      danger: true,
      run: () => onDelete(course),
    },
  ].filter(Boolean)

  useEffect(() => {
    if (!position) return undefined
    const close = () => setPosition(null)
    const closeOutside = (event) => {
      if (!panelRef.current?.contains(event.target) && !triggerRef.current?.contains(event.target)) close()
    }
    const closeOnKey = (event) => { if (event.key === 'Escape') close() }
    window.addEventListener('pointerdown', closeOutside)
    window.addEventListener('scroll', close, true)
    window.addEventListener('resize', close)
    window.addEventListener('keydown', closeOnKey)
    return () => {
      window.removeEventListener('pointerdown', closeOutside)
      window.removeEventListener('scroll', close, true)
      window.removeEventListener('resize', close)
      window.removeEventListener('keydown', closeOnKey)
    }
  }, [position])

  function toggleMenu() {
    if (position) {
      setPosition(null)
      return
    }
    const rect = triggerRef.current.getBoundingClientRect()
    const width = 240
    const height = Math.min(320, actions.length * 38 + 10)
    setPosition({
      left: Math.max(8, Math.min(rect.right - width, window.innerWidth - width - 8)),
      top: Math.max(8, Math.min(rect.bottom + 5, window.innerHeight - height - 8)),
    })
  }

  return <>
    <button ref={triggerRef} type="button" className="admin-actions-trigger" aria-label={`Actions for ${course.title}`} aria-expanded={Boolean(position)} onClick={toggleMenu}>Actions <ChevronDown size={14} /></button>
    {position && createPortal(<div ref={panelRef} className="admin-actions-menu-panel" style={position}>
      {actions.map(({ label, Icon, danger, run }) => <button
        type="button"
        className={danger ? 'danger' : ''}
        key={label}
        onClick={() => { setPosition(null); run(course) }}
      ><Icon size={14} />{label}</button>)}
    </div>, document.body)}
  </>
}

function Field({ field, value, onChange, richText = false, error }) {
  const [name, label, type, options] = field
  const inputValue = type === 'json' ? (typeof value === 'string' ? value : JSON.stringify(value ?? {}, null, 2)) : value ?? ''
  const errorText = Array.isArray(error)
    ? error.map((item) => typeof item === 'string' ? item : JSON.stringify(item)).join(' ')
    : error && typeof error === 'object'
      ? JSON.stringify(error)
      : error
  const fieldError = errorText ? <p className="admin-field-error" role="alert">{errorText}</p> : null
  if (type === 'file') return <label>{label}{typeof value === 'string' && value && <small className="admin-file-retained">Existing upload is kept unless you choose a replacement.</small>}<input type="file" onChange={(event) => onChange(name, event.target.files?.[0] || null)} />{fieldError}</label>
  if (type === 'checkbox') return <label className="admin-checkbox"><input type="checkbox" checked={Boolean(value)} onChange={(event) => onChange(name, event.target.checked)} /><span>{label}</span>{fieldError}</label>
  if (richText) return <label className="admin-rich-text">{label}<ReactQuill theme="snow" value={inputValue} onChange={(html) => onChange(name, html)} />{fieldError}</label>
  if (type === 'textarea') return <label>{label}<textarea rows="5" value={inputValue} onChange={(event) => onChange(name, event.target.value)} />{fieldError}</label>
  if (type === 'select') return <label>{label}<select value={inputValue} onChange={(event) => {
    const option = options.find((item) => String(item?.value ?? item) === event.target.value)
    onChange(name, typeof option?.value === 'number' ? option.value : event.target.value)
  }}><option value="">Select</option>{options.map((option) => {
    const value = option?.value ?? option
    const label = option?.label ?? String(option).replaceAll('_', ' ')
    return <option value={value} key={value}>{label}</option>
  })}</select>{fieldError}</label>
  return <label>{label}<input type={type} value={inputValue} onChange={(event) => onChange(name, type === 'number' ? (event.target.value === '' ? '' : Number(event.target.value)) : event.target.value)} />{fieldError}</label>
}

function getFormErrorState(requestError) {
  const data = requestError.data
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    return { fieldErrors: {}, message: requestError.message }
  }

  const rawDetail = data.detail
  const detail = rawDetail
    && typeof rawDetail === 'object'
    && !Array.isArray(rawDetail)
    && Object.keys(rawDetail).length === 1
    && Object.prototype.hasOwnProperty.call(rawDetail, 'detail')
    ? rawDetail.detail
    : rawDetail
  const fieldErrors = detail && typeof detail === 'object' && !Array.isArray(detail)
    ? detail
    : Object.fromEntries(Object.entries(data).filter(([key]) => key !== 'detail' && key !== 'message'))
  const formatMessages = (value) => {
    if (Array.isArray(value)) return value.map(formatMessages).filter(Boolean).join(' ')
    if (value && typeof value === 'object') {
      return Object.entries(value)
        .map(([field, messages]) => `${field.replace(/_/g, ' ')}: ${formatMessages(messages)}`)
        .join('; ')
    }
    return value === null || value === undefined ? '' : String(value)
  }
  const summary = Object.entries(fieldErrors)
    .map(([field, messages]) => `${field.replace(/_/g, ' ')}: ${formatMessages(messages)}`)
    .join('; ')

  return {
    fieldErrors,
    message: typeof detail === 'string'
      ? detail
      : Array.isArray(detail)
        ? formatMessages(detail)
        : typeof data.message === 'string'
          ? data.message
          : summary || requestError.message,
  }
}

function getRequestErrorMessage(requestError) {
  return getFormErrorState(requestError).message
}

function EntityEditor({ title, fields, initial, onSave, onClose, busy, fieldErrors = {}, notice, submitLabel = 'Save Draft', secondarySubmitLabel, collapsibleFieldNames = [] }) {
  const [values, setValues] = useState(initial || {})
  const [dirty, setDirty] = useState(false)
  const [jsonErrors, setJsonErrors] = useState({})
  const advancedNames = new Set(collapsibleFieldNames)
  const basicFields = fields.filter(([name]) => !advancedNames.has(name))
  const advancedFields = fields.filter(([name]) => advancedNames.has(name))
  useEffect(() => {
    if (!dirty) return undefined
    const handler = (event) => {
      event.preventDefault()
      event.returnValue = ''
    }
    window.addEventListener('beforeunload', handler)
    return () => window.removeEventListener('beforeunload', handler)
  }, [dirty])
  function change(name, value) {
    setDirty(true)
    setValues((current) => ({ ...current, [name]: value }))
    setJsonErrors((current) => ({ ...current, [name]: undefined }))
  }
  async function submit(event) {
    event.preventDefault()
    const payload = { ...values }
    const errors = {}
    fields.filter((field) => field[2] === 'json').forEach(([name]) => {
      if (typeof payload[name] === 'string') {
        try { payload[name] = JSON.parse(payload[name]) } catch { errors[name] = 'Enter valid JSON.' }
      }
    })
    if (Object.keys(errors).length) {
      setJsonErrors(errors)
      return
    }
    setJsonErrors({})
    await onSave(payload, { continueToTopics: event.nativeEvent?.submitter?.value === 'save-add-topics' })
  }
  function closeEditor() {
    if (dirty && !window.confirm('Discard unsaved changes?')) return
    onClose()
  }
  const renderFields = (items) => items.map((field) => <Field field={field} value={values[field[0]]} onChange={change} richText={field[0] === 'body' && values.block_type === 'RICH_TEXT'} error={jsonErrors[field[0]] || fieldErrors[field[0]]} key={field[0]} />)
  return <div className="admin-modal-backdrop"><section className="admin-modal" role="dialog" aria-modal="true"><header><div><span className="eyebrow">CONTENT EDITOR</span><h2>{title}</h2></div><button type="button" className="icon-button" aria-label="Close editor" onClick={closeEditor}><X size={18} /></button></header><form onSubmit={submit}>{notice && <p className="admin-editor-notice" role="status">{notice}</p>}<div className="admin-form-grid">{renderFields(basicFields)}</div>{advancedFields.length > 0 && <details className="admin-advanced-settings"><summary>Advanced settings</summary><div className="admin-form-grid">{renderFields(advancedFields)}</div></details>}<footer><button type="button" className="button button-outline" onClick={closeEditor}>Cancel</button>{secondarySubmitLabel && <button type="submit" value="save-add-topics" className="button button-outline" disabled={busy}>{secondarySubmitLabel}</button>}<button type="submit" value="save" className="button button-primary" disabled={busy}>{busy ? 'Saving…' : submitLabel}</button></footer></form></section></div>
}

function CrudSection({ resource, title, fields, columns, initial, description, extraAction, params = EMPTY_PARAMS, reorderKind, parentId, publicationEnabled = false, embedded = false, reloadKey = 0 }) {
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(true)
  const [editing, setEditing] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [toast, setToast] = useState('')
  const [query, setQuery] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [relatedOptions, setRelatedOptions] = useState({})
  const hasTopicField = fields.some(([name]) => name === 'topic')
  const hasCourseField = fields.some(([name]) => name === 'course')
  useEffect(() => {
    let active = true
    async function loadRelated() {
      try {
        const [topicData, courseData] = await Promise.all([
          hasTopicField ? adminService.cms.listAll('topics') : [],
          hasCourseField ? adminService.cms.list('courses') : [],
        ])
        if (!active) return
        setRelatedOptions({
          topic: listItems(topicData).map((topic) => ({
            value: topic.id,
            label: topic.title,
          })),
          course: listItems(courseData).map((course) => ({ value: course.id, label: course.title })),
        })
      } catch (requestError) {
        if (active) setError(getRequestErrorMessage(requestError))
      }
    }
    loadRelated()
    return () => { active = false }
  }, [hasCourseField, hasTopicField])
  const editorFields = useMemo(() => fields
    .filter(([name]) => name !== 'is_published')
    .map((field) => relatedOptions[field[0]]
      ? [field[0], field[1], 'select', relatedOptions[field[0]]]
      : field), [fields, relatedOptions])
  const load = useCallback(async () => {
    try { setRows(listItems(await adminService.cms.list(resource, params))); setError('') }
    catch (requestError) { setError(requestError.message) }
    finally { setLoading(false) }
  }, [resource, params])
  useEffect(() => {
    const timer = window.setTimeout(load, 0)
    return () => window.clearTimeout(timer)
  }, [load, reloadKey])
  async function save(payload) {
    setBusy(true)
    setFieldErrors({})
    try {
      if (editing?.id) await adminService.cms.update(resource, editing.id, payload)
      else await adminService.cms.create(resource, payload)
      setEditing(null)
      setToast(editing?.id ? 'Changes saved.' : 'Record created.')
      await load()
    } catch (requestError) {
      const formError = getFormErrorState(requestError)
      setFieldErrors(formError.fieldErrors)
      setError(formError.message)
    }
    finally { setBusy(false) }
  }
  async function remove(row) {
    if (!window.confirm(`Delete ${row.title || row.name || row.id}?`)) return
    try {
      const result = await adminService.cms.delete(resource, row.id)
      setToast(result?.archived ? result.detail : 'Record deleted.')
      await load()
    }
    catch (requestError) { setError(getRequestErrorMessage(requestError)) }
  }
  async function togglePublication(row) {
    const operation = row.is_published ? 'unpublish' : 'publish'
    try {
      await adminService.cms.action(resource, row.id, operation)
      setToast(row.is_published ? 'Resource unpublished.' : 'Resource published.')
      await load()
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }
  async function move(index, direction) {
    const next = [...rows]
    const target = index + direction
    if (target < 0 || target >= next.length) return
    ;[next[index], next[target]] = [next[target], next[index]]
    try {
      await adminService.cms.reorder(reorderKind, parentId, next.map((item) => item.id))
      setRows(next)
      setToast('Order saved.')
    } catch (requestError) { setError(getRequestErrorMessage(requestError)) }
  }
  const visibleRows = useMemo(() => {
    const term = query.trim().toLowerCase()
    if (!term) return rows
    return rows.filter((row) => columns.some((column) => String(row[column] ?? '').toLowerCase().includes(term)))
  }, [columns, query, rows])
  return <section className={embedded ? 'admin-embedded-crud' : ''}>{embedded
    ? <header className="admin-embedded-crud-heading"><div><h3>{title}</h3><p>{description}</p></div><div className="admin-header-actions">{extraAction}<button type="button" className="button button-primary" onClick={() => { setFieldErrors({}); setEditing(initial || {}) }}><Plus size={14} /> Add</button></div></header>
    : <PageHeader eyebrow="CONTENT MANAGEMENT" title={title} description={description} action={<div className="admin-header-actions">{extraAction}<button type="button" className="button button-primary" onClick={() => { setFieldErrors({}); setEditing(initial || {}) }}>Create new</button></div>} />}
    {toast && <Toast message={toast} />}{error && <div className="admin-alert" role="alert">{error}</div>}<label className="admin-search"><input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder={`Search ${title.toLowerCase()}`} /></label>{loading ? <div className="admin-skeleton" /> : <DataTable columns={columns} rows={visibleRows} onEdit={setEditing} onDelete={remove} onTogglePublication={publicationEnabled ? togglePublication : null} onMove={reorderKind && parentId && !query ? move : null} />}{editing && <EntityEditor title={editing.id ? `Edit ${title}` : `Create ${title}`} fields={editorFields} initial={editing} onSave={save} onClose={() => setEditing(null)} busy={busy} fieldErrors={fieldErrors} />}</section>
}

function Overview({ stats }) {
  const currency = new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }).format(Number(stats?.payments?.verified_amount || 0))
  const cards = [
    ['Published courses', stats?.courses?.published, 'Course catalog'],
    ['Draft courses', stats?.courses?.draft, 'Awaiting review'],
    ['Coming soon', stats?.courses?.coming_soon, 'Public course previews'],
    ['Total topics', stats?.content?.topics, 'All topic records'],
    ['Published topics', stats?.content?.published_topics, 'Topic publication flag is on'],
    ['Draft topics', stats?.content?.draft_topics, 'Topic publication flag is off'],
    ['Visible topics', stats?.content?.visible_topics, 'Available on student learning pages'],
    ['Hidden by parent', stats?.content?.hidden_by_parent, 'Subset of published topics'],
    ['Students', stats?.students, 'Registered accounts'],
    ['Enrollments', stats?.enrollments?.total, `${stats?.enrollments?.active || 0} active`],
    ['Verified payments', stats?.payments?.verified, currency],
  ]
  return <section>
    <PageHeader eyebrow="JODUSKILLS ADMINISTRATION" title="Operations overview" description="Manage curriculum, learner operations, internships, payments, and certificates from one workspace." />
    <div className="admin-stat-grid">{cards.map(([label, value, note]) => <article key={label}><span>{label}</span><strong>{value ?? 0}</strong><small>{note}</small></article>)}</div>
    <p className="admin-publication-counting-rules">Total topics equals published plus draft topics. “Hidden by parent” is a subset of published topics, not an additional count. Student-visible topics require a published topic, a published course with a publication timestamp, and an active category. Module publication does not gate the flat student topic list.</p>
    <section className="admin-publication-summary">
      <header><span className="eyebrow">COURSE PUBLICATION</span><h2>Course-wise summary</h2></header>
      {(stats?.course_publication || []).length
        ? <div className="admin-table-wrap"><table className="admin-table">
          <thead><tr><th>Course</th><th>Total topics</th><th>Visible topics</th><th>Draft topics</th><th>Content readiness</th></tr></thead>
          <tbody>{stats.course_publication.map((course) => <tr key={course.id}>
            <td><Link to={`/admin-dashboard/courses/${course.id}`}>{course.name}</Link></td>
            <td>{course.total_topics}</td>
            <td>{course.visible_topics}</td>
            <td>{course.draft_topics}</td>
            <td><StatusBadge value={course.content_readiness} /></td>
          </tr>)}</tbody>
        </table></div>
        : <div className="admin-empty"><BookOpen size={26} /><h2>No courses found.</h2></div>}
    </section>
    <div className="admin-overview-grid">
      <section><span className="eyebrow">CONTENT HEALTH</span><h2>Curriculum readiness</h2><p>{stats?.content?.topics || 0} topics · {stats?.content?.content_blocks || 0} lesson blocks · {stats?.content?.assessments || 0} assessments</p></section>
      <section><span className="eyebrow">OPERATIONS</span><h2>Payment and certificate status</h2><p>{stats?.payments?.pending || 0} pending payments · {stats?.certificates?.valid || 0} valid certificates · {stats?.certificates?.revoked || 0} revoked</p></section>
    </div>
  </section>
}

function CourseSection({ user, onCoursesChanged }) {
  const navigate = useNavigate()
  const [courses, setCourses] = useState([])
  const [categories, setCategories] = useState([])
  const [loading, setLoading] = useState(true)
  const [toast, setToast] = useState('')
  const [error, setError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [editing, setEditing] = useState(null)
  const [busy, setBusy] = useState(false)
  const [query, setQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [deleteDialog, setDeleteDialog] = useState(null)
  const [deleteTitle, setDeleteTitle] = useState('')
  const [deleteError, setDeleteError] = useState('')
  const [deleteBusy, setDeleteBusy] = useState(false)
  const [deleteLoadingId, setDeleteLoadingId] = useState(null)
  const load = useCallback(async () => {
    try {
      const [courseData, categoryData] = await Promise.all([
        adminService.cms.list('courses'),
        adminService.cms.list('categories'),
      ])
      setCourses(listItems(courseData))
      setCategories(listItems(categoryData))
      setError('')
    } catch (requestError) { setError(requestError.message) }
    finally { setLoading(false) }
  }, [])
  useEffect(() => {
    const timer = window.setTimeout(load, 0)
    return () => window.clearTimeout(timer)
  }, [load])
  function actionErrorMessage(requestError) {
    const data = requestError.data
    if (typeof data?.detail === 'string') return data.detail
    if (Array.isArray(data?.blocking_reasons)) return data.blocking_reasons.join(' ')
    if (typeof data?.confirmation === 'string') return data.confirmation
    return requestError.message
  }

  async function action(course, operation, skipConfirmation = false) {
    if (operation === 'publish') {
      navigate(`/admin-dashboard/courses/${course.id}`)
      return true
    }
    const confirmation = operation === 'archive'
      ? `Archive "${course.title}"? It will no longer appear in the public catalog.`
      : operation === 'unpublish'
        ? `Unpublish "${course.title}"? It will no longer appear in the public catalog.`
        : null
    if (confirmation && !skipConfirmation && !window.confirm(confirmation)) return false
    try {
      await adminService.cms.action('courses', course.id, operation)
      const messages = {
        publish: 'Course published.',
        unpublish: 'Course unpublished. Its identity and learner history are preserved.',
        'coming-soon': 'Course is now listed as coming soon.',
        draft: 'Course removed from the public list and returned to draft.',
        archive: 'Course archived.',
        restore: 'Course restored as a draft.',
        duplicate: 'Course duplicated as a draft.',
      }
      setToast(messages[operation] || 'Course updated.')
      await load()
      await onCoursesChanged?.()
      return true
    } catch (requestError) {
      setError(actionErrorMessage(requestError))
      return false
    }
  }

  async function beginDelete(course) {
    setDeleteLoadingId(course.id)
    setError('')
    try {
      const summary = await adminService.cms.courseDeletionPreview(course.id)
      setDeleteDialog({ course, summary })
      setDeleteTitle('')
      setDeleteError('')
    } catch (requestError) {
      setError(actionErrorMessage(requestError))
    } finally { setDeleteLoadingId(null) }
  }

  async function deleteCourse() {
    if (!deleteDialog || deleteTitle.trim() !== deleteDialog.summary.title) return
    setDeleteBusy(true)
    setDeleteError('')
    try {
      await adminService.cms.delete('courses', deleteDialog.course.id, { confirmation: deleteTitle.trim() })
      setDeleteDialog(null)
      setDeleteTitle('')
      setToast('Course permanently deleted.')
      await load()
      await onCoursesChanged?.()
    } catch (requestError) {
      setDeleteError(actionErrorMessage(requestError))
      if (Array.isArray(requestError.data?.blocking_reasons)) {
        setDeleteDialog((current) => current && ({
          ...current,
          summary: {
            ...current.summary,
            can_delete: false,
            archive_allowed: requestError.data.archive_allowed,
            blocking_reasons: requestError.data.blocking_reasons,
          },
        }))
      }
    } finally { setDeleteBusy(false) }
  }

  async function exportCourse(course) {
    try { await adminService.cms.exportCourse(course.id) }
    catch (requestError) { setError(actionErrorMessage(requestError)) }
  }

  async function save(payload, { continueToTopics = false } = {}) {
    setBusy(true)
    setFieldErrors({})
    setError('')
    try {
      const coursePayload = {}
      editorFields.forEach(([name, , type]) => {
        const value = payload[name]
        if (type === 'file' && !(typeof File !== 'undefined' && value instanceof File)) return
        coursePayload[name] = value
      })
      const savedCourse = editing?.id
        ? await adminService.cms.update('courses', editing.id, coursePayload)
        : await adminService.cms.create('courses', coursePayload)
      setEditing(null)
      setToast(editing?.id ? 'Course updated.' : 'Course created.')
      await load()
      if (!editing?.id && continueToTopics && savedCourse?.id) {
        navigate(`/admin-dashboard/courses/${savedCourse.id}`)
      }
    } catch (requestError) {
      const formError = getFormErrorState(requestError)
      setFieldErrors(formError.fieldErrors)
      setError(formError.message)
    }
    finally { setBusy(false) }
  }
  function editCourse(course) {
    setFieldErrors({})
    setToast('')
    if (course.status === 'ARCHIVED') {
      setError('Archived courses cannot be edited. Restore the course from its Actions menu first.')
      return
    }
    setError('')
    setEditing(course)
  }
  const courseFields = [
    ['title', 'Course title', 'text'], ['slug', 'Slug (auto-generated)', 'text'],
    ['category', 'Category', 'select', categories.map((category) => ({ value: category.id, label: category.name }))],
    ['thumbnail', 'Thumbnail', 'file'], ['short_description', 'Short description', 'textarea'],
    ['description', 'Detailed description', 'textarea'], ['difficulty', 'Difficulty', 'select', ['BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'ALL_LEVELS']],
    ['language', 'Language', 'text'], ['prerequisites', 'Prerequisites', 'textarea'],
    ['learning_outcomes', 'Learning outcomes', 'textarea'], ['estimated_duration_minutes', 'Duration (minutes)', 'number'],
    ['is_free', 'Free course', 'checkbox'], ['sequential_learning_enabled', 'Sequential learning', 'checkbox'],
    ['display_order', 'Display order', 'number'],
  ]
  const editorFields = courseFields
  const editorNotice = ''
  const initialCourse = {
    status: 'DRAFT',
    difficulty: 'BEGINNER',
    language: 'English',
    is_free: true,
    sequential_learning_enabled: true,
    estimated_duration_minutes: 0,
    display_order: 0,
  }
  const visibleCourses = useMemo(() => {
    const term = query.trim().toLowerCase()
    return courses.filter((course) => {
      const matchesStatus = statusFilter === 'ALL' || course.status === statusFilter
      const matchesQuery = !term || [
        course.title, course.slug, course.category_name, course.status,
      ].some((value) => String(value || '').toLowerCase().includes(term))
      return matchesStatus && matchesQuery
    })
  }, [courses, query, statusFilter])

  const isAdmin = user?.role === 'ADMIN' || user?.is_superuser
  return <section>
    <PageHeader eyebrow="COURSE STUDIO" title="Courses" description="Open a course to review and manage its ordered topics and learning content." action={<div className="admin-header-actions"><button type="button" className="button button-outline" onClick={() => navigate('/admin-dashboard/courses/import')}><Upload size={15} /> Import course</button><button type="button" className="button button-primary" onClick={() => { setFieldErrors({}); setError(''); setEditing(initialCourse) }}><Plus size={16} /> Create course</button></div>} />
    {toast && <Toast message={toast} />}
    {error && <div className="admin-alert" role="alert">{error}</div>}
    <div className="admin-course-toolbar">
      <label className="admin-search"><Search size={16} /><input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search courses" aria-label="Search courses" /></label>
      <label className="admin-course-status-filter">Status<select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} aria-label="Filter courses by status"><option value="ALL">All statuses</option><option value="DRAFT">Draft</option><option value="COMING_SOON">Coming soon</option><option value="PUBLISHED">Published</option><option value="ARCHIVED">Archived</option></select></label>
    </div>
    {loading ? <div className="admin-skeleton" /> : visibleCourses.length
      ? <div className="admin-course-grid">{visibleCourses.map((course) => (
        <article className="admin-course-card" key={course.id}>
          <button type="button" className="admin-course-card-open" onClick={() => navigate(`/admin-dashboard/courses/${course.id}`)} aria-label={`Open ${course.title}`}>
            {course.thumbnail_url
              ? <img src={course.thumbnail_url} alt="" loading="lazy" />
              : <span className="admin-course-card-placeholder"><BookOpen size={28} /></span>}
            <span className="admin-course-card-status"><StatusBadge value={course.status} /></span>
          </button>
          <div className="admin-course-card-body">
            <span className="admin-course-category">{course.category_name || 'Uncategorized'}</span>
            <h2>{course.title}</h2>
            <p>{course.short_description || 'No short description added.'}</p>
            <div className="admin-course-card-meta"><span>{course.topic_count || 0} topics</span></div>
            <div className="admin-course-card-actions">
              <button type="button" className="button button-primary" onClick={() => navigate(`/admin-dashboard/courses/${course.id}`)}>Open Course</button>
              <button type="button" className="button button-outline" onClick={() => editCourse(course)}><Pencil size={14} /> Edit</button>
              <CourseActionsMenu
                course={course}
                isAdmin={isAdmin}
                onEdit={editCourse}
                onManageCurriculum={(selected) => navigate(`/admin-dashboard/courses/${selected.id}`)}
                onPreview={(selected) => navigate(`/admin-preview/${selected.id}`)}
                onAction={action}
                onExport={exportCourse}
                onDelete={beginDelete}
              />
            </div>
          </div>
        </article>
      ))}</div>
      : <div className="admin-empty"><BookOpen size={28} /><h2>{query || statusFilter !== 'ALL' ? 'No matching courses' : 'No courses yet'}</h2><p>{query || statusFilter !== 'ALL' ? 'Change the search or status filter.' : 'Create a course to begin building its curriculum.'}</p></div>}
    {editing && <EntityEditor
      title={editing.id ? 'Edit Course Details' : 'Create course'}
      fields={editorFields}
      initial={editing}
      onSave={save}
      onClose={() => setEditing(null)}
      busy={busy}
      fieldErrors={fieldErrors}
      notice={editorNotice}
      submitLabel={editing.id ? 'Save Changes' : 'Save Draft'}
      secondarySubmitLabel={!editing.id ? 'Save & Add Topics' : undefined}
      collapsibleFieldNames={['prerequisites', 'learning_outcomes', 'estimated_duration_minutes', 'is_free', 'sequential_learning_enabled', 'display_order']}
    />}
    {deleteLoadingId && <div className="admin-alert" role="status">Loading deletion details…</div>}
    {deleteDialog && <div className="admin-modal-backdrop"><section className="admin-modal admin-delete-modal" role="dialog" aria-modal="true" aria-labelledby="course-delete-title">
      <header><div><span className="eyebrow">PERMANENT DELETION</span><h2 id="course-delete-title">Delete {deleteDialog.summary.title}?</h2></div><button type="button" className="icon-button" aria-label="Close delete confirmation" onClick={() => { setDeleteDialog(null); setDeleteError('') }}><X size={18} /></button></header>
      <div className="admin-delete-content">
        <p>This permanently removes the course and its curriculum. Confirm the related-record counts before continuing.</p>
        <div className="admin-delete-counts">{[
          ['Topics', 'topics'], ['Assessments', 'assessments'], ['Resources', 'resources'],
          ['Course enrollments', 'enrollments'], ['Internship programs', 'internship_programs'],
          ['Internship enrollments', 'internship_enrollments'], ['Payments', 'payments'], ['Certificates', 'certificates'],
          ['Topic progress', 'topic_progress'], ['Bookmarks', 'bookmarks'],
          ['Assessment attempts', 'assessment_attempts'], ['Guest attempts', 'guest_assessment_attempts'],
        ].map(([label, key]) => <div key={key}><span>{label}</span><strong>{deleteDialog.summary.counts[key] || 0}</strong></div>)}</div>
        {!deleteDialog.summary.can_delete && <div className="admin-delete-blockers"><strong>Deletion is blocked</strong><ul>{deleteDialog.summary.blocking_reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>{deleteDialog.summary.archive_allowed && <button type="button" className="button button-outline" onClick={async () => { if (await action(deleteDialog.course, 'archive', true)) setDeleteDialog(null) }}>Archive instead</button>}</div>}
        {deleteDialog.summary.can_delete && <label className="admin-delete-confirmation">Type <strong>{deleteDialog.summary.title}</strong> to confirm<input type="text" value={deleteTitle} onChange={(event) => setDeleteTitle(event.target.value)} autoComplete="off" /></label>}
        {deleteError && <div className="admin-alert" role="alert">{deleteError}</div>}
        <footer><button type="button" className="button button-outline" onClick={() => { setDeleteDialog(null); setDeleteError('') }}>Cancel</button>{deleteDialog.summary.can_delete && <button type="button" className="button button-danger" onClick={deleteCourse} disabled={deleteBusy || deleteTitle.trim() !== deleteDialog.summary.title}>{deleteBusy ? 'Deleting…' : 'Permanently delete'}</button>}</footer>
      </div>
    </section></div>}
  </section>
}

function StudioBreadcrumbs({ items }) {
  const backTarget = items.length > 1 ? items[items.length - 2] : items[0]
  return <nav className="admin-studio-breadcrumbs" aria-label="Course Studio breadcrumb">
    {backTarget?.to && <Link className="admin-studio-back" to={backTarget.to}><ArrowLeft size={14} /> Back</Link>}
    {items.map((item, index) => <span key={`${item.label}-${index}`}>
      {index > 0 && <ChevronRight size={14} aria-hidden="true" />}
      {item.to ? <Link to={item.to}>{item.label}</Link> : <strong aria-current="page">{item.label}</strong>}
    </span>)}
  </nav>
}

function CourseTopicsSection({ courseId, onStatsChanged }) {
  const navigate = useNavigate()
  const [activeCourseTab, setActiveCourseTab] = useState('topics')
  const [course, setCourse] = useState(null)
  const [topics, setTopics] = useState([])
  const [selectedTopicIds, setSelectedTopicIds] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [validationIssues, setValidationIssues] = useState([])
  const [toast, setToast] = useState('')
  const [editing, setEditing] = useState(null)
  const [fieldErrors, setFieldErrors] = useState({})
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    try {
      const [courseData, topicData] = await Promise.all([
        adminService.cms.detail('courses', courseId),
        adminService.cms.courseTopics(Number(courseId)),
      ])
      setCourse(courseData)
      const topicRows = listItems(topicData)
      setTopics(topicRows)
      setSelectedTopicIds(topicRows.filter((topic) => topic.is_published).map((topic) => topic.id))
      setError('')
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    } finally {
      setLoading(false)
    }
  }, [courseId])

  useEffect(() => {
    const timer = window.setTimeout(load, 0)
    return () => window.clearTimeout(timer)
  }, [load])

  const topicFields = [
    ['title', 'Topic title', 'text'],
    ['introduction', 'Introduction', 'textarea'],
    ['learning_objectives', 'Learning objectives', 'textarea'],
    ['estimated_read_time_minutes', 'Estimated reading time (minutes)', 'number'],
    ['requires_assessment', 'Requires assessment', 'checkbox'],
  ]

  async function saveTopic(payload) {
    setBusy(true)
    setFieldErrors({})
    try {
      const data = Object.fromEntries(topicFields.map(([key]) => [key, payload[key]]))
      if (editing.id) await adminService.cms.update('topics', editing.id, data)
      else await adminService.cms.createCourseTopic(Number(courseId), data)
      setEditing(null)
      setToast(editing.id ? 'Topic updated.' : 'Topic created as a draft.')
      await load()
      await onStatsChanged?.()
    } catch (requestError) {
      const formError = getFormErrorState(requestError)
      setFieldErrors(formError.fieldErrors)
      setError(formError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleBulkTopicsComplete(result) {
    const created = result.created_count ?? result.count ?? 0
    const skipped = result.skipped_count ?? 0
    const failed = result.failed_count ?? 0
    setToast(`Created ${created}, skipped ${skipped}, failed ${failed}.`)
    if (created > 0) {
      await load()
      await onStatsChanged?.()
    }
  }

  async function removeTopic(topic) {
    if (!window.confirm(`Delete "${topic.title}"? If learner records depend on it, it will be hidden and archived instead.`)) return
    try {
      const result = await adminService.cms.delete('topics', topic.id)
      setToast(result?.archived ? result.detail : 'Topic deleted.')
      await load()
      await onStatsChanged?.()
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function reorderTopic(index, direction) {
    const next = [...topics]
    const target = index + direction
    if (target < 0 || target >= next.length) return
    ;[next[index], next[target]] = [next[target], next[index]]
    try {
      await adminService.cms.reorder('topics', Number(courseId), next.map((item) => item.id), 'course')
      setTopics(next)
      setToast('Topic order saved.')
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function toggleTopicPublication(topic) {
    if (!topic.is_published) {
      navigate(`/admin-dashboard/courses/${courseId}/topics/${topic.id}`)
      return
    }
    try {
      await adminService.cms.action('topics', topic.id, 'unpublish')
      setToast('Topic unpublished.')
      await load()
      await onStatsChanged?.()
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function validateCourse() {
    try {
      const result = await adminService.cms.validateCourse(
        Number(courseId),
        selectedTopicIds.map(Number),
      )
      setValidationIssues(result.issues || [])
      setError(result.valid ? '' : result.errors.join(' '))
      setToast(result.valid ? 'Course validation passed.' : 'Resolve the validation issues before publishing.')
    } catch (requestError) {
      setValidationIssues(requestError.data?.issues || [])
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function publishCourse() {
    if (!selectedTopicIds.length) {
      setError('Select at least one topic for publication.')
      return
    }
    if (!window.confirm(`Publish "${course.title}" and ${selectedTopicIds.length} selected topics? Unselected topics will remain drafts.`)) return
    try {
      await adminService.cms.publishCourse(
        Number(courseId),
        selectedTopicIds.map(Number),
      )
      setToast(`Course published with ${selectedTopicIds.length} selected topics.`)
      await load()
      await onStatsChanged?.()
    } catch (requestError) {
      setValidationIssues(requestError.data?.issues || [])
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function unpublishCourse() {
    if (!window.confirm(`Unpublish "${course.title}"? It will be hidden from learners.`)) return
    try {
      await adminService.cms.action('courses', courseId, 'unpublish')
      setToast('Course unpublished. Its identity and learner history are preserved.')
      await load()
      await onStatsChanged?.()
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  const archived = course?.status === 'ARCHIVED'
  const previewUrl = `/admin-preview/${courseId}`
  return <section className="admin-studio-page">
    <StudioBreadcrumbs items={[
      { label: 'Courses', to: '/admin-dashboard/courses' },
      { label: course?.title || 'Course' },
    ]} />
    <PageHeader
      eyebrow="COURSE STUDIO"
      title={course?.title || (loading ? 'Loading course…' : 'Course not found')}
      description="Add, reorder, preview and publish topics from one ordered list."
      action={<div className="admin-header-actions">
        <button type="button" className="button button-outline" onClick={() => window.open(previewUrl, '_blank', 'noopener')} disabled={!course}><Eye size={15} /> Preview course</button>
        {course?.status === 'PUBLISHED'
          ? <button type="button" className="button button-outline" onClick={unpublishCourse}>Unpublish course</button>
          : course && !archived && <><button type="button" className="button button-outline" onClick={validateCourse}>Validate selected</button><button type="button" className="button button-primary" onClick={publishCourse}>Publish selected</button></>}
      </div>}
    />
    {course && <div className="admin-studio-parent-row"><StatusBadge value={course.status} /><span>{topics.length} topics</span><button type="button" className="button button-outline" onClick={() => window.open(previewUrl, '_blank', 'noopener')}>Full student preview</button></div>}
    {archived && <div className="admin-alert">Restore this course from the course list before adding curriculum.</div>}
    {toast && <Toast message={toast} />}
    {validationIssues.length ? <PublicationIssues issues={validationIssues} /> : error && <div className="admin-alert" role="alert">{error}</div>}
    <div className="admin-course-management-tabs" role="tablist" aria-label="Course management">
      <button type="button" role="tab" aria-selected={activeCourseTab === 'topics'} className={activeCourseTab === 'topics' ? 'active' : ''} onClick={() => setActiveCourseTab('topics')}>Topics</button>
      <button type="button" role="tab" aria-selected={activeCourseTab === 'projects'} className={activeCourseTab === 'projects' ? 'active' : ''} onClick={() => setActiveCourseTab('projects')}>Mini Projects</button>
    </div>
    {activeCourseTab === 'projects'
      ? <CourseMiniProjectsSection courseId={courseId} archived={archived} />
      : loading ? <div className="admin-skeleton" /> : <div className="admin-studio-panel">
      <header className="admin-studio-panel-heading">
        <div><h2>All Topics</h2><p>{topics.length} topics in course order</p></div>
        <button type="button" className="button button-primary" disabled={archived} onClick={() => setEditing({
          title: '',
          introduction: '',
          learning_objectives: '',
          estimated_read_time_minutes: 0,
          requires_assessment: true,
        })}><Plus size={16} /> Add topic</button>
      </header>
      {!archived && <BulkAddTopicsPanel courseId={courseId} disabled={archived} defaultOpen onComplete={handleBulkTopicsComplete} />}
      <p className="admin-publication-counting-rules">Select topics to include when publishing this course. Only selected topics are validated and published; unselected topics stay drafts. Existing published topics remain published.</p>
      {topics.length
        ? <div className="admin-document-list">{topics.map((topic, index) => <article className="admin-document-row" key={topic.id}>
          <button type="button" className="admin-document-open" onClick={() => navigate(`/admin-dashboard/courses/${courseId}/topics/${topic.id}`)}>
            <FileText size={19} /><span><strong>{topic.title}</strong><small>{topic.has_content ? 'Content added' : 'No content yet'} · {topic.estimated_read_time_minutes || 0} min</small></span><StatusBadge value={topic.is_published ? 'PUBLISHED' : 'DRAFT'} /><ChevronRight size={17} />
          </button>
          <div className="admin-folder-actions">
            {course?.status !== 'PUBLISHED' && <label className="admin-topic-publication-select"><input
              type="checkbox"
              checked={selectedTopicIds.includes(topic.id)}
              onChange={(event) => setSelectedTopicIds((current) => event.target.checked
                ? [...new Set([...current, topic.id])]
                : current.filter((id) => id !== topic.id))}
            /> Select</label>}
            <button type="button" aria-label={`Move ${topic.title} up`} title="Move up" disabled={archived || index === 0} onClick={() => reorderTopic(index, -1)}><ArrowUp size={15} /></button>
            <button type="button" aria-label={`Move ${topic.title} down`} title="Move down" disabled={archived || index === topics.length - 1} onClick={() => reorderTopic(index, 1)}><ArrowDown size={15} /></button>
            <button type="button" aria-label={`Preview ${topic.title}`} title="Preview topic" onClick={() => window.open(`${previewUrl}?topicId=${topic.id}`, '_blank', 'noopener')}><Eye size={15} /></button>
            <button type="button" aria-label={`Edit ${topic.title}`} title={archived ? 'Restore the course before editing curriculum.' : 'Edit topic'} disabled={archived} onClick={() => setEditing(topic)}><Pencil size={15} /></button>
            <button type="button" aria-label={`Delete ${topic.title}`} title={archived ? 'Restore the course before deleting curriculum.' : 'Delete topic'} className="danger" disabled={archived} onClick={() => removeTopic(topic)}><Trash2 size={15} /></button>
            {!archived && <button type="button" onClick={() => toggleTopicPublication(topic)}>{topic.is_published ? 'Unpublish' : 'Review & publish'}</button>}
          </div>
        </article>)}</div>
        : <div className="admin-studio-empty"><FileText size={28} /><h3>No topics yet</h3><p>Create a topic or paste a list of topic names above.</p></div>}
    </div>}
    {editing && <EntityEditor
      title={editing.id ? 'Edit topic' : 'Add topic'}
      fields={topicFields}
      initial={editing}
      onSave={saveTopic}
      onClose={() => setEditing(null)}
      busy={busy}
      fieldErrors={fieldErrors}
      submitLabel={editing.id ? 'Save changes' : 'Create draft topic'}
    />}
  </section>
}

export function CourseModulesSection({ courseId }) {
  const navigate = useNavigate()
  const [course, setCourse] = useState(null)
  const [modules, setModules] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [validationIssues, setValidationIssues] = useState([])
  const [toast, setToast] = useState('')
  const [editing, setEditing] = useState(null)
  const [fieldErrors, setFieldErrors] = useState({})
  const [busy, setBusy] = useState(false)
  const [bulkText, setBulkText] = useState('')
  const [bulkBusy, setBulkBusy] = useState(false)
  const [moduleImportFile, setModuleImportFile] = useState(null)
  const [moduleImportPreview, setModuleImportPreview] = useState(null)
  const [moduleImportBusy, setModuleImportBusy] = useState(false)

  const load = useCallback(async () => {
    try {
      const [courseData, moduleData] = await Promise.all([
        adminService.cms.detail('courses', courseId),
        adminService.cms.list('modules', { course: Number(courseId) }),
      ])
      setCourse(courseData)
      setModules(listItems(moduleData))
      setError('')
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    } finally {
      setLoading(false)
    }
  }, [courseId])

  useEffect(() => {
    const timer = window.setTimeout(load, 0)
    return () => window.clearTimeout(timer)
  }, [load])

  const bulkTitles = useMemo(
    () => bulkText.split(/\r?\n/).map((value) => value.trim()).filter(Boolean),
    [bulkText],
  )
  const bulkLimitExceeded = bulkTitles.length > 50
  const existingModuleSlugs = useMemo(
    () => new Set(modules.map((module) => module.slug)),
    [modules],
  )
  const bulkConflicts = useMemo(() => {
    const seen = new Set()
    return bulkTitles.filter((title) => {
      const slug = title.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
      if (!slug || existingModuleSlugs.has(slug) || seen.has(slug)) return true
      seen.add(slug)
      return false
    })
  }, [bulkTitles, existingModuleSlugs])

  async function saveModule(payload) {
    setBusy(true)
    setFieldErrors({})
    try {
      const data = Object.fromEntries(['title', 'description', 'display_order'].map((key) => [key, payload[key]]))
      if (editing.id) await adminService.cms.update('modules', editing.id, data)
      else await adminService.cms.create('modules', { ...data, course: Number(courseId) })
      setEditing(null)
      setToast(editing.id ? 'Module updated.' : 'Module created as a draft.')
      await load()
    } catch (requestError) {
      const formError = getFormErrorState(requestError)
      setFieldErrors(formError.fieldErrors)
      setError(formError.message)
    } finally {
      setBusy(false)
    }
  }

  async function removeModule(module) {
    if (!window.confirm(`Delete "${module.title}"? If learner records depend on it, it will be hidden and archived instead.`)) return
    try {
      const result = await adminService.cms.delete('modules', module.id)
      setToast(result?.archived ? result.detail : 'Module deleted.')
      await load()
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function reorderModule(index, direction) {
    const next = [...modules]
    const target = index + direction
    if (target < 0 || target >= next.length) return
    ;[next[index], next[target]] = [next[target], next[index]]
    try {
      await adminService.cms.reorder('modules', Number(courseId), next.map((item) => item.id))
      setModules(next)
      setToast('Module order saved.')
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function createBulkModules() {
    if (!bulkTitles.length || bulkLimitExceeded || bulkConflicts.length) return
    setBulkBusy(true)
    try {
      const result = await adminService.cms.createModules(Number(courseId), bulkTitles)
      setBulkText('')
      setToast(`${result.count} modules created as drafts.`)
      await load()
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    } finally {
      setBulkBusy(false)
    }
  }

  async function previewModuleFile(file) {
    setModuleImportFile(file)
    setModuleImportPreview(null)
    if (!file) return
    try {
      const preview = await adminService.cms.previewModuleImport(Number(courseId), file)
      setModuleImportPreview(preview)
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function importModuleFile() {
    if (!moduleImportFile || !moduleImportPreview?.valid) return
    setModuleImportBusy(true)
    try {
      const result = await adminService.cms.importModule(Number(courseId), moduleImportFile)
      setToast('Module and nested resources imported as drafts.')
      navigate(`/admin-dashboard/courses/${courseId}/modules/${result.module.id}`)
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    } finally {
      setModuleImportBusy(false)
    }
  }

  async function exportModule(module) {
    try {
      await adminService.cms.exportModule(Number(courseId), module.id)
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function toggleModulePublication(module) {
    const operation = module.is_published ? 'unpublish' : 'publish'
    try {
      await adminService.cms.action('modules', module.id, operation)
      setToast(module.is_published ? 'Module unpublished.' : 'Module published.')
      await load()
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function validateCourse() {
    try {
      const topicData = await adminService.cms.courseTopics(Number(courseId))
      const topicIds = listItems(topicData).filter((topic) => topic.is_published).map((topic) => topic.id)
      const result = await adminService.cms.validateCourse(Number(courseId), topicIds)
      setValidationIssues(result.issues || [])
      setError(result.valid ? '' : result.errors.join(' '))
      setToast(result.valid ? 'Course validation passed.' : 'Resolve the validation issues before publishing.')
    } catch (requestError) {
      setValidationIssues(requestError.data?.issues || [])
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function publishCourse() {
    if (!window.confirm(`Publish "${course.title}" and its validated draft curriculum?`)) return
    try {
      const topicData = await adminService.cms.courseTopics(Number(courseId))
      const topicIds = listItems(topicData).filter((topic) => topic.is_published).map((topic) => topic.id)
      await adminService.cms.publishCourse(Number(courseId), topicIds)
      setToast('Course published.')
      await load()
    } catch (requestError) {
      setValidationIssues(requestError.data?.issues || [])
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function unpublishCourse() {
    if (!window.confirm(`Unpublish "${course.title}"? It will be hidden from learners.`)) return
    try {
      await adminService.cms.action('courses', courseId, 'unpublish')
      setToast('Course unpublished. Its identity and learner history are preserved.')
      await load()
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  const previewUrl = `/admin-preview/${courseId}`
  const moduleFields = [
    ['title', 'Module title', 'text'],
    ['description', 'Description', 'textarea'],
    ['display_order', 'Display order', 'number'],
  ]

  return <section className="admin-studio-page">
    <StudioBreadcrumbs items={[
      { label: 'Courses', to: '/admin-dashboard/courses' },
      { label: course?.title || 'Course' },
    ]} />
    <PageHeader
      eyebrow="COURSE STUDIO"
      title={course?.title || (loading ? 'Loading course…' : 'Course not found')}
      description={course?.short_description || ''}
      action={<div className="admin-header-actions">
        <button type="button" className="button button-outline" onClick={() => window.open(previewUrl, '_blank', 'noopener')} disabled={!course}><Eye size={15} /> Preview course</button>
        {course?.status === 'PUBLISHED'
          ? <button type="button" className="button button-outline" onClick={unpublishCourse}>Unpublish</button>
          : course && course.status !== 'ARCHIVED' && <><button type="button" className="button button-outline" onClick={validateCourse}>Validate</button><button type="button" className="button button-primary" onClick={publishCourse}>Publish</button></>}
      </div>}
    />
    {course && <div className="admin-studio-parent-row"><StatusBadge value={course.status} /><span>{modules.length} modules</span><button type="button" className="button button-outline" onClick={() => navigate(`/admin-preview/${courseId}`)}>Full student preview</button></div>}
    {course?.status === 'ARCHIVED' && <div className="admin-alert">Restore this course from the course list before adding curriculum.</div>}
    {toast && <Toast message={toast} />}
    {validationIssues.length ? <PublicationIssues issues={validationIssues} /> : error && <div className="admin-alert" role="alert">{error}</div>}
    {loading ? <div className="admin-skeleton" /> : <div className="admin-studio-panel">
      <header className="admin-studio-panel-heading"><div><h2>Modules</h2><p>Open a module to manage its topics.</p></div><button type="button" className="button button-primary" disabled={course?.status === 'ARCHIVED'}       onClick={() => setEditing({ title: '', description: '', display_order: Math.max(0, ...modules.map((item) => item.display_order || 0)) + 1 })}><Plus size={16} /> Add module</button></header>
      {course?.status !== 'ARCHIVED' && <>
        <details className="admin-studio-bulk">
          <summary>Bulk add modules</summary>
          <p>Paste one module title per line. New modules remain drafts.</p>
          <textarea value={bulkText} onChange={(event) => setBulkText(event.target.value)} rows={4} aria-label="Module titles, one per line" placeholder={'Module title\nAnother module'} />
          <div><span>{bulkTitles.length} / 50 modules</span>{bulkConflicts.length > 0 && <span className="admin-field-error">Duplicate or invalid titles: {bulkConflicts.join(', ')}</span>}</div>
          {bulkLimitExceeded && <p className="admin-field-error">A single bulk request can create at most 50 modules.</p>}
          <button type="button" className="button button-outline" disabled={!bulkTitles.length || Boolean(bulkConflicts.length) || bulkLimitExceeded || bulkBusy} onClick={createBulkModules}>{bulkBusy ? 'Adding…' : 'Add modules'}</button>
        </details>
        <details className="admin-studio-bulk">
          <summary>Import a module from JSON</summary>
          <div className="admin-header-actions">
            <button type="button" className="button button-outline" onClick={() => downloadJsonFile('joduskills-module-template.json', {
              format_version: 1,
              module: {
                title: 'Module title',
                slug: '',
                description: '',
                display_order: 1,
                topics: [{
                  title: 'Topic title',
                  slug: '',
                  introduction: '',
                  learning_objectives: '',
                  estimated_read_time_minutes: 0,
                  display_order: 1,
                  requires_assessment: false,
                  content_blocks: [],
                  code_examples: [],
                  interview_questions: [],
                  practice_exercises: [],
                  study_materials: [],
                  projects: [],
                  assessments: [],
                }],
              },
            })}><Download size={14} /> Download template</button>
            <button type="button" className="button button-outline" onClick={() => navigate('/admin-dashboard/courses/import')}>Import complete course</button>
          </div>
          <p>Upload an exported module or a schema-compatible JSON file. The module and its resources are created as drafts; existing content is not overwritten.</p>
          <input type="file" accept=".json,application/json" aria-label="Module JSON file" onChange={(event) => previewModuleFile(event.target.files?.[0] || null)} />
          {moduleImportPreview && <div className={`admin-import-preview ${moduleImportPreview.valid ? 'valid' : 'invalid'}`}><h3>{moduleImportPreview.valid ? 'Module preview ready' : 'Module needs attention'}</h3><div>{Object.entries(moduleImportPreview.counts || {}).map(([label, count]) => <span key={label}><strong>{count}</strong>{label}</span>)}</div>{moduleImportPreview.errors?.length > 0 && <ul>{moduleImportPreview.errors.map((message) => <li key={message}>{message}</li>)}</ul>}{moduleImportPreview.warnings?.map((message) => <p key={message}>{message}</p>)}</div>}
          {moduleImportPreview?.valid && <button type="button" className="button button-primary" disabled={moduleImportBusy} onClick={importModuleFile}>{moduleImportBusy ? 'Importing…' : 'Import as draft module'}</button>}
        </details>
      </>}
      {modules.length
        ? <div className="admin-folder-list">{modules.map((module, index) => <article className="admin-folder-row" key={module.id}>
          <button type="button" className="admin-folder-open" onClick={() => navigate(`/admin-dashboard/courses/${courseId}/modules/${module.id}`)}>
            <FolderTree size={20} /><span><strong>{module.title}</strong><small>{module.topic_count || 0} topics</small></span><StatusBadge value={module.is_published ? 'PUBLISHED' : 'DRAFT'} /><ChevronRight size={17} />
          </button>
          <div className="admin-folder-actions">
            <button type="button" aria-label={`Move ${module.title} up`} title="Move up" disabled={course?.status === 'ARCHIVED' || index === 0} onClick={() => reorderModule(index, -1)}><ArrowUp size={15} /></button>
            <button type="button" aria-label={`Move ${module.title} down`} title="Move down" disabled={course?.status === 'ARCHIVED' || index === modules.length - 1} onClick={() => reorderModule(index, 1)}><ArrowDown size={15} /></button>
            <button type="button" aria-label={`Preview ${module.title}`} title="Preview module" onClick={() => window.open(`${previewUrl}?moduleId=${module.id}`, '_blank', 'noopener')}><Eye size={15} /></button>
            <button type="button" aria-label={`Export ${module.title}`} title="Export module JSON" onClick={() => exportModule(module)}><Download size={15} /></button>
            <button type="button" aria-label={`Edit ${module.title}`} title={course?.status === 'ARCHIVED' ? 'Restore the course before editing curriculum.' : 'Edit module'} disabled={course?.status === 'ARCHIVED'} onClick={() => setEditing(module)}><Pencil size={15} /></button>
            <button type="button" aria-label={`Delete ${module.title}`} title={course?.status === 'ARCHIVED' ? 'Restore the course before deleting curriculum.' : 'Delete module'} className="danger" disabled={course?.status === 'ARCHIVED'} onClick={() => removeModule(module)}><Trash2 size={15} /></button>
            {course?.status !== 'ARCHIVED' && <button type="button" onClick={() => toggleModulePublication(module)}>{module.is_published ? 'Unpublish' : 'Publish'}</button>}
          </div>
        </article>)}</div>
        : <div className="admin-studio-empty"><FolderTree size={28} /><h3>No modules yet</h3><p>Add a module or paste a list of module titles above.</p></div>}
    </div>}
    {editing && <EntityEditor
      title={editing.id ? 'Edit module' : 'Add module'}
      fields={moduleFields}
      initial={editing}
      onSave={saveModule}
      onClose={() => setEditing(null)}
      busy={busy}
      fieldErrors={fieldErrors}
      submitLabel={editing.id ? 'Save changes' : 'Create draft module'}
    />}
  </section>
}

export function ModuleTopicsSection({ courseId, moduleId }) {
  const navigate = useNavigate()
  const [course, setCourse] = useState(null)
  const [module, setModule] = useState(null)
  const [topics, setTopics] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [toast, setToast] = useState('')
  const [editing, setEditing] = useState(null)
  const [fieldErrors, setFieldErrors] = useState({})
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    try {
      const [courseData, moduleData, topicData] = await Promise.all([
        adminService.cms.detail('courses', courseId),
        adminService.cms.detail('modules', moduleId),
        adminService.cms.listAll('topics', { module: Number(moduleId) }),
      ])
      if (Number(moduleData.course) !== Number(courseId)) throw new Error('This module does not belong to the selected course.')
      setCourse(courseData)
      setModule(moduleData)
      setTopics(listItems(topicData))
      setError('')
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    } finally {
      setLoading(false)
    }
  }, [courseId, moduleId])

  useEffect(() => {
    const timer = window.setTimeout(load, 0)
    return () => window.clearTimeout(timer)
  }, [load])
  const topicFields = [
    ['title', 'Topic title', 'text'],
    ['introduction', 'Introduction', 'textarea'],
    ['learning_objectives', 'Learning objectives', 'textarea'],
    ['estimated_read_time_minutes', 'Estimated reading time (minutes)', 'number'],
    ['display_order', 'Display order', 'number'],
    ['requires_assessment', 'Requires assessment', 'checkbox'],
  ]

  async function saveTopic(payload) {
    setBusy(true)
    setFieldErrors({})
    try {
      const fields = ['title', 'introduction', 'learning_objectives', 'estimated_read_time_minutes', 'display_order', 'requires_assessment']
      const data = Object.fromEntries(fields.map((key) => [key, payload[key]]))
      if (editing.id) await adminService.cms.update('topics', editing.id, data)
      else await adminService.cms.create('topics', { ...data, module: Number(moduleId) })
      setEditing(null)
      setToast(editing.id ? 'Topic updated.' : 'Topic created as a draft.')
      await load()
    } catch (requestError) {
      const formError = getFormErrorState(requestError)
      setFieldErrors(formError.fieldErrors)
      setError(formError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleBulkTopicsComplete(result) {
    const created = result.created_count ?? result.count ?? 0
    const skipped = result.skipped_count ?? 0
    const failed = result.failed_count ?? 0
    setToast(`Created ${created}, skipped ${skipped}, failed ${failed}.`)
    if (created > 0) await load()
  }

  async function removeTopic(topic) {
    if (!window.confirm(`Delete "${topic.title}"? If learner records depend on it, it will be hidden and archived instead.`)) return
    try {
      const result = await adminService.cms.delete('topics', topic.id)
      setToast(result?.archived ? result.detail : 'Topic deleted.')
      await load()
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function reorderTopic(index, direction) {
    const next = [...topics]
    const target = index + direction
    if (target < 0 || target >= next.length) return
    ;[next[index], next[target]] = [next[target], next[index]]
    try {
      await adminService.cms.reorder('topics', Number(moduleId), next.map((item) => item.id))
      setTopics(next)
      setToast('Topic order saved.')
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  async function toggleTopicPublication(topic) {
    const operation = topic.is_published ? 'unpublish' : 'publish'
    try {
      await adminService.cms.action('topics', topic.id, operation)
      setToast(topic.is_published ? 'Topic unpublished.' : 'Topic published.')
      await load()
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }

  return <section className="admin-studio-page">
    <StudioBreadcrumbs items={[
      { label: 'Courses', to: '/admin-dashboard/courses' },
      { label: course?.title || 'Course', to: `/admin-dashboard/courses/${courseId}` },
      { label: module?.title || 'Module' },
    ]} />
    <PageHeader eyebrow="COURSE STUDIO" title={module?.title || (loading ? 'Loading module…' : 'Module not found')} description={course?.title || ''} action={<div className="admin-header-actions">
      <button type="button" className="button button-outline" onClick={() => window.open(`/admin-preview/${courseId}?moduleId=${moduleId}`, '_blank', 'noopener')}><Eye size={15} /> Preview module</button>
      <button type="button" className="button button-primary" disabled={course?.status === 'ARCHIVED'} onClick={() => setEditing({ title: '', introduction: '', learning_objectives: '', estimated_read_time_minutes: 0, display_order: Math.max(0, ...topics.map((item) => item.display_order || 0)) + 1, requires_assessment: true })}><Plus size={16} /> Add topic</button>
    </div>} />
    {toast && <Toast message={toast} />}
    {error && <div className="admin-alert" role="alert">{error}</div>}
    {loading ? <div className="admin-skeleton" /> : <div className="admin-studio-panel">
      <header className="admin-studio-panel-heading"><div><h2>Topics</h2><p>{topics.length} topics in this module</p></div><button type="button" className="button button-outline" onClick={() => window.open(`/admin-preview/${courseId}?moduleId=${moduleId}`, '_blank', 'noopener')}>Student preview</button></header>
      {course?.status !== 'ARCHIVED' && <BulkAddTopicsPanel courseId={courseId} moduleId={moduleId} disabled={course?.status === 'ARCHIVED'} onComplete={handleBulkTopicsComplete} />}
      {topics.length
        ? <div className="admin-document-list">{topics.map((topic, index) => <article className="admin-document-row" key={topic.id}>
          <button type="button" className="admin-document-open" onClick={() => navigate(`/admin-dashboard/courses/${courseId}/modules/${moduleId}/topics/${topic.id}`)}>
            <FileText size={19} /><span><strong>{topic.title}</strong><small>{topic.has_content ? 'Content added' : 'No content yet'} · {topic.estimated_read_time_minutes || 0} min</small></span><StatusBadge value={topic.is_published ? 'PUBLISHED' : 'DRAFT'} /><ChevronRight size={17} />
          </button>
          <div className="admin-folder-actions">
            <button type="button" aria-label={`Move ${topic.title} up`} title="Move up" disabled={course?.status === 'ARCHIVED' || index === 0} onClick={() => reorderTopic(index, -1)}><ArrowUp size={15} /></button>
            <button type="button" aria-label={`Move ${topic.title} down`} title="Move down" disabled={course?.status === 'ARCHIVED' || index === topics.length - 1} onClick={() => reorderTopic(index, 1)}><ArrowDown size={15} /></button>
            <button type="button" aria-label={`Preview ${topic.title}`} title="Preview topic" onClick={() => window.open(`/admin-preview/${courseId}?moduleId=${moduleId}&topicId=${topic.id}`, '_blank', 'noopener')}><Eye size={15} /></button>
            <button type="button" aria-label={`Edit ${topic.title}`} title={course?.status === 'ARCHIVED' ? 'Restore the course before editing curriculum.' : 'Edit topic'} disabled={course?.status === 'ARCHIVED'} onClick={() => setEditing(topic)}><Pencil size={15} /></button>
            <button type="button" aria-label={`Delete ${topic.title}`} title={course?.status === 'ARCHIVED' ? 'Restore the course before deleting curriculum.' : 'Delete topic'} className="danger" disabled={course?.status === 'ARCHIVED'} onClick={() => removeTopic(topic)}><Trash2 size={15} /></button>
            {course?.status !== 'ARCHIVED' && <button type="button" onClick={() => toggleTopicPublication(topic)}>{topic.is_published ? 'Unpublish' : 'Publish'}</button>}
          </div>
        </article>)}</div>
        : <div className="admin-studio-empty"><FileText size={28} /><h3>No topics yet</h3><p>Add a topic or paste a list of topic titles above.</p></div>}
    </div>}
    {editing && <EntityEditor
      title={editing.id ? 'Edit topic' : 'Add topic'}
      fields={topicFields}
      initial={editing}
      onSave={saveTopic}
      onClose={() => setEditing(null)}
      busy={busy}
      fieldErrors={fieldErrors}
      submitLabel={editing.id ? 'Save changes' : 'Create draft topic'}
    />}
  </section>
}

function TopicStudioSection({ courseId, topicId, onStatsChanged }) {
  const [course, setCourse] = useState(null)
  const [module, setModule] = useState(null)
  const [topic, setTopic] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([
      adminService.cms.detail('courses', courseId),
      adminService.cms.detail('topics', topicId),
    ]).then(async ([courseData, topicData]) => {
      const moduleData = await adminService.cms.detail('modules', topicData.module)
      if (Number(moduleData.course) !== Number(courseId)) {
        throw new Error('This topic does not belong to the selected course.')
      }
      if (active) {
        setCourse(courseData)
        setModule(moduleData)
        setTopic(topicData)
      }
    }).catch((requestError) => {
      if (active) setError(getRequestErrorMessage(requestError))
    })
    return () => { active = false }
  }, [courseId, topicId])

  if (error && !topic) return <div className="admin-studio-page"><div className="admin-alert" role="alert">{error}</div></div>
  if (!course || !module || !topic) return <div className="admin-studio-page"><div className="admin-skeleton" /></div>

  if (course.status === 'ARCHIVED') return <div className="admin-alert">Restore the archived course before editing its curriculum.</div>
  return <TopicVisualEditor
    course={course}
    module={module}
    topic={topic}
    onPublicationChanged={onStatsChanged}
  />
}

export function BuilderSection() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const [courses, setCourses] = useState([])
  const [courseId, setCourseId] = useState(() => searchParams.get('course') || '')
  const [modules, setModules] = useState([])
  const [topics, setTopics] = useState([])
  const [selectedTopic, setSelectedTopic] = useState(() => searchParams.get('topic') || '')
  const [error, setError] = useState('')
  const [validationIssues, setValidationIssues] = useState([])
  const [toast, setToast] = useState('')
  const [courseRevision, setCourseRevision] = useState(0)
  const [nodeEditing, setNodeEditing] = useState(null)
  const [nodeBusy, setNodeBusy] = useState(false)
  const [nodeFieldErrors, setNodeFieldErrors] = useState({})
  const [bulkModuleText, setBulkModuleText] = useState('')
  const [bulkModuleBusy, setBulkModuleBusy] = useState(false)
  const selectedCourse = courses.find((course) => String(course.id) === courseId)
  const canEditCourse = Boolean(selectedCourse && selectedCourse.status !== 'ARCHIVED')
  const canPublishCourse = ['DRAFT', 'COMING_SOON'].includes(selectedCourse?.status)
  const bulkModuleTitles = useMemo(
    () => bulkModuleText.split(/\r?\n/).map((title) => title.trim()).filter(Boolean),
    [bulkModuleText],
  )
  const bulkModuleDuplicates = useMemo(() => {
    const normalize = (title) => title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
    const existing = new Set(modules.map((module) => normalize(module.title)))
    const seen = new Set()
    return bulkModuleTitles.filter((title) => {
      const key = normalize(title)
      if (!key || existing.has(key) || seen.has(key)) return true
      seen.add(key)
      return false
    })
  }, [bulkModuleTitles, modules])
  const bulkModuleLimitExceeded = bulkModuleTitles.length > 50
  const readOnlyMessage = selectedCourse?.status === 'ARCHIVED'
    ? 'Archived courses are read-only. Restore the course from Courses before editing it.'
    : ''

  useEffect(() => {
    adminService.cms.list('courses')
      .then((data) => setCourses(listItems(data)))
      .catch((requestError) => setError(getRequestErrorMessage(requestError)))
  }, [])
  useEffect(() => {
    const next = new URLSearchParams(searchParams)
    if (courseId) next.set('course', courseId)
    else next.delete('course')
    if (selectedTopic) next.set('topic', String(selectedTopic))
    else next.delete('topic')
    if (next.toString() !== searchParams.toString()) setSearchParams(next, { replace: true })
  }, [courseId, selectedTopic, searchParams, setSearchParams])
  useEffect(() => {
    if (!courseId) return
    Promise.all([
      adminService.cms.listAll('modules', { course: courseId }),
      adminService.cms.courseTopics(courseId),
    ]).then(([moduleData, topicData]) => {
      const moduleRows = listItems(moduleData)
      setModules(moduleRows)
      setTopics(listItems(topicData).filter((topic) => moduleRows.some((module) => module.id === topic.module)))
    }).catch((requestError) => setError(getRequestErrorMessage(requestError)))
  }, [courseId, courseRevision])
  async function createModule() {
    if (!canEditCourse) { setError(readOnlyMessage); return }
    setNodeFieldErrors({})
    setNodeEditing({
      resource: 'modules',
      initial: { course: Number(courseId), title: '', slug: '', description: '', display_order: modules.length + 1 },
    })
  }
  async function createBulkModules() {
    if (!canEditCourse || !bulkModuleTitles.length || bulkModuleDuplicates.length || bulkModuleLimitExceeded) return
    setBulkModuleBusy(true)
    setError('')
    try {
      const result = await adminService.cms.createModules(Number(courseId), bulkModuleTitles)
      setBulkModuleText('')
      setToast(`${result.count} modules added as drafts.`)
      setCourseRevision((revision) => revision + 1)
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    } finally { setBulkModuleBusy(false) }
  }
  async function createTopic(moduleId) {
    if (!canEditCourse) { setError(readOnlyMessage); return }
    setNodeFieldErrors({})
    setNodeEditing({
      resource: 'topics',
      initial: { module: moduleId, title: '', slug: '', introduction: '', learning_objectives: '', estimated_read_time_minutes: 0, display_order: topics.filter((topic) => topic.module === moduleId).length + 1, requires_assessment: true },
    })
  }
  async function saveNode(payload) {
    if (!nodeEditing) return
    setNodeBusy(true)
    setNodeFieldErrors({})
    try {
      const fields = nodeEditing.resource === 'modules'
        ? ['title', 'slug', 'description', 'display_order']
        : ['title', 'slug', 'introduction', 'learning_objectives', 'estimated_read_time_minutes', 'display_order', 'requires_assessment']
      const data = Object.fromEntries(fields.map((field) => [field, payload[field]]))
      if (nodeEditing.initial.id) {
        await adminService.cms.update(nodeEditing.resource, nodeEditing.initial.id, data)
      } else {
        const parentField = nodeEditing.resource === 'modules' ? 'course' : 'module'
        data[parentField] = nodeEditing.initial[parentField]
        await adminService.cms.create(nodeEditing.resource, data)
      }
      setNodeEditing(null)
      setToast(nodeEditing.initial.id ? 'Curriculum item updated.' : 'Curriculum item created as a draft.')
      setCourseRevision((revision) => revision + 1)
    } catch (requestError) {
      const formError = getFormErrorState(requestError)
      setNodeFieldErrors(formError.fieldErrors)
      setError(formError.message)
    } finally { setNodeBusy(false) }
  }
  async function removeNode(resource, item) {
    if (!window.confirm(`Delete "${item.title}"? If learner records depend on it, it will be hidden and archived instead.`)) return
    try {
      const result = await adminService.cms.delete(resource, item.id)
      if (resource === 'topics' && String(selectedTopic) === String(item.id)) setSelectedTopic('')
      setToast(result?.archived ? result.detail : 'Curriculum item deleted.')
      setCourseRevision((revision) => revision + 1)
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }
  async function toggleNodePublication(resource, item) {
    if (resource === 'topics' && !item.is_published) {
      navigate(`/admin-dashboard/courses/${courseId}/topics/${item.id}`)
      return
    }
    const operation = item.is_published ? 'unpublish' : 'publish'
    try {
      await adminService.cms.action(resource, item.id, operation)
      setToast(item.is_published ? 'Curriculum item unpublished.' : 'Curriculum item published.')
      setCourseRevision((revision) => revision + 1)
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }
  async function moveItems(kind, parentId, rows, index, direction) {
    if (!canEditCourse) { setError(readOnlyMessage); return }
    const target = index + direction
    if (target < 0 || target >= rows.length) return
    const next = [...rows]
    ;[next[index], next[target]] = [next[target], next[index]]
    try {
      await adminService.cms.reorder(kind, parentId, next.map((item) => item.id))
      setCourseRevision((revision) => revision + 1)
      setToast('Order saved.')
    } catch (requestError) { setError(getRequestErrorMessage(requestError)) }
  }
  async function validateCourse() {
    try {
      const topicIds = topics.filter((topic) => topic.is_published).map((topic) => topic.id)
      const result = await adminService.cms.validateCourse(Number(courseId), topicIds)
      setValidationIssues(result.issues || [])
      setToast(result.valid ? 'Course validation passed.' : 'Course needs attention.')
      setError(result.valid ? '' : result.errors.join(' '))
    } catch (requestError) {
      setValidationIssues(requestError.data?.issues || [])
      setError(getRequestErrorMessage(requestError))
    }
  }
  async function publishCourse() {
    if (!canPublishCourse) { setError('Only draft or coming-soon courses can be published.'); return }
    if (!window.confirm('Publish this course? Validated draft changes will become publicly visible.')) return
    try {
      const topicIds = topics.filter((topic) => topic.is_published).map((topic) => topic.id)
      const result = await adminService.cms.publishCourse(Number(courseId), topicIds)
      setCourses((current) => current.map((course) => String(course.id) === courseId
        ? { ...course, status: result.status || 'PUBLISHED', ever_published: true }
        : course))
      setToast('Course published.')
      setCourseRevision((revision) => revision + 1)
    } catch (requestError) {
      setValidationIssues(requestError.data?.issues || [])
      setError(getRequestErrorMessage(requestError))
    }
  }
  async function unpublishCourse() {
    if (!selectedCourse || selectedCourse.status !== 'PUBLISHED') return
    if (!window.confirm('Unpublish this course? Its lessons will be hidden until you publish it again.')) return
    try {
      const result = await adminService.cms.action('courses', selectedCourse.id, 'unpublish')
      setCourses((current) => current.map((course) => course.id === selectedCourse.id
        ? { ...course, status: result.status || 'DRAFT', ever_published: true }
        : course))
      setError('')
      setToast('Course unpublished. Its existing identity and learner history are preserved.')
      setCourseRevision((revision) => revision + 1)
    } catch (requestError) { setError(getRequestErrorMessage(requestError)) }
  }
  function saveDraft() {
    if (!canEditCourse) { setError(readOnlyMessage); return }
    setToast('Draft content is saved as you make changes.')
  }
  async function duplicateCourse() {
    if (!selectedCourse) return
    try {
      const duplicate = await adminService.cms.action('courses', selectedCourse.id, 'duplicate')
      setCourses((current) => [...current, duplicate])
      setCourseId(String(duplicate.id))
      setSelectedTopic('')
      setToast('Draft duplicate created. You can now edit it.')
      setError('')
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError))
    }
  }
  const builderActions = courseId && selectedCourse
    ? <div className="admin-header-actions">
      <button type="button" className="button button-outline" onClick={() => window.open(`/admin-preview/${courseId}`, '_blank', 'noopener')}>Preview</button>
      {canEditCourse
        ? <>
          <button type="button" className="button button-outline" onClick={saveDraft}>Save Draft</button>
          <button type="button" className="button button-outline" onClick={validateCourse}>Validate</button>
          {canPublishCourse && <button type="button" className="button button-primary" onClick={publishCourse}>Publish course</button>}
          {selectedCourse.status === 'PUBLISHED' && <button type="button" className="button button-outline" onClick={unpublishCourse}>Unpublish course</button>}
        </>
        : <button type="button" className="button button-primary" onClick={() => navigate('/admin-dashboard/courses')}>Restore in Courses</button>}
      {selectedCourse.ever_published && <button type="button" className="button button-outline" onClick={duplicateCourse}>Duplicate optionally</button>}
    </div>
    : null

  return <section>
    <PageHeader eyebrow="VISUAL COURSE BUILDER" title="Course Builder" description="Add, edit and stage curriculum on the existing course. Draft additions stay hidden until explicitly published." action={builderActions} />
    <div className="admin-builder">
      <aside>
        <label>Course<select value={courseId} onChange={(event) => { setCourseId(event.target.value); setSelectedTopic(''); setError('') }}><option value="">Select course</option>{courses.map((course) => <option value={course.id} key={course.id}>{course.title}</option>)}</select></label>
        {canEditCourse && <>
          <button type="button" className="button button-outline" onClick={createModule}>Add module</button>
          <details className="admin-bulk-modules">
            <summary>Bulk add modules</summary>
            <p>Enter one module title per line. All modules are created as drafts.</p>
            <textarea value={bulkModuleText} onChange={(event) => setBulkModuleText(event.target.value)} rows={5} placeholder={'Module title\nAnother module'} aria-label="Module titles, one per line" />
            <span>{bulkModuleTitles.length} module{bulkModuleTitles.length === 1 ? '' : 's'} detected</span>
            {bulkModuleLimitExceeded && <p className="admin-field-error">Create no more than 50 modules at a time.</p>}
            {bulkModuleDuplicates.length > 0 && <p className="admin-field-error">Resolve duplicate or empty-slug titles before creating: {bulkModuleDuplicates.join(', ')}</p>}
            <button type="button" className="button button-outline" onClick={createBulkModules} disabled={!bulkModuleTitles.length || Boolean(bulkModuleDuplicates.length) || bulkModuleLimitExceeded || bulkModuleBusy}>
              {bulkModuleBusy ? 'Creating…' : 'Create modules'}
            </button>
          </details>
        </>}
        <div className="admin-builder-tree">{modules.map((module, moduleIndex) => <article key={module.id}>
          <header><strong>{module.title}</strong><StatusBadge value={module.is_published ? 'PUBLISHED' : 'DRAFT'} />{canEditCourse && <div>
            <button type="button" disabled={moduleIndex === 0} onClick={() => moveItems('modules', Number(courseId), modules, moduleIndex, -1)} aria-label={`Move ${module.title} up`}><ArrowUp size={13} /></button>
            <button type="button" disabled={moduleIndex === modules.length - 1} onClick={() => moveItems('modules', Number(courseId), modules, moduleIndex, 1)} aria-label={`Move ${module.title} down`}><ArrowDown size={13} /></button>
            <button type="button" onClick={() => { setNodeFieldErrors({}); setNodeEditing({ resource: 'modules', initial: module }) }}>Edit</button>
            <button type="button" className="danger" onClick={() => removeNode('modules', module)}>Delete</button>
            {selectedCourse?.status !== 'ARCHIVED' && <button type="button" onClick={() => toggleNodePublication('modules', module)}>{module.is_published ? 'Unpublish' : 'Publish'}</button>}
            <button type="button" onClick={() => createTopic(module.id)}>+ Topic</button>
          </div>}</header>
          {topics.filter((topic) => topic.module === module.id).map((topic, topicIndex, moduleTopics) => <div className="admin-builder-topic" key={topic.id}>
            <button type="button" className={String(selectedTopic) === String(topic.id) ? 'active' : ''} onClick={() => navigate(`/admin-dashboard/courses/${courseId}/modules/${module.id}/topics/${topic.id}`)}>{topic.title}<ChevronRight size={14} /></button>
            {canEditCourse && <div>
              <StatusBadge value={topic.is_published ? 'PUBLISHED' : 'DRAFT'} />
              <button type="button" disabled={topicIndex === 0} onClick={() => moveItems('topics', module.id, moduleTopics, topicIndex, -1)} aria-label={`Move ${topic.title} up`}><ArrowUp size={12} /></button>
              <button type="button" disabled={topicIndex === moduleTopics.length - 1} onClick={() => moveItems('topics', module.id, moduleTopics, topicIndex, 1)} aria-label={`Move ${topic.title} down`}><ArrowDown size={12} /></button>
              <button type="button" onClick={() => { setNodeFieldErrors({}); setNodeEditing({ resource: 'topics', initial: topic }) }}>Edit</button>
              <button type="button" className="danger" onClick={() => removeNode('topics', topic)}>Delete</button>
              {selectedCourse?.status !== 'ARCHIVED' && <button type="button" onClick={() => toggleNodePublication('topics', topic)}>{topic.is_published ? 'Unpublish' : 'Publish'}</button>}
            </div>}
          </div>)}
        </article>)}</div>
      </aside>
      <div className="admin-builder-editor">
        {!courseId
          ? <div className="admin-empty"><FolderTree size={28} /><h2>Select a course</h2><p>Choose a course to manage its draft curriculum.</p></div>
          : !selectedCourse
            ? <div className="admin-empty"><FolderTree size={28} /><h2>Loading course</h2><p>Course details are being loaded.</p></div>
            : !canEditCourse
              ? <div className="admin-empty"><FolderTree size={28} /><h2>Read-only course</h2><p>{readOnlyMessage}</p></div>
              : selectedTopic
                ? <div className="admin-empty"><FolderTree size={28} /><h2>Topic editor</h2><p>Open the topic workspace to edit and save all content together.</p><button type="button" className="button button-primary" onClick={() => {
                    const selected = topics.find((topic) => String(topic.id) === String(selectedTopic))
                    if (selected) navigate(`/admin-dashboard/courses/${courseId}/modules/${selected.module}/topics/${selected.id}`)
                  }}>Open topic editor</button></div>
                : <div className="admin-empty"><FolderTree size={28} /><h2>Select a topic</h2><p>Choose a topic to edit lesson blocks and resources.</p></div>}
      </div>
    </div>
    {selectedCourse && <p className="admin-builder-status">Status: <StatusBadge value={selectedCourse.status} /> {canEditCourse ? 'Draft changes save as you make them.' : readOnlyMessage}</p>}
    {selectedCourse?.ever_published && selectedCourse.status === 'DRAFT' && <p className="admin-builder-revision-note" role="status">The course is currently unpublished. New curriculum can be added under the same course identity; each addition stays hidden until explicit publication. Existing module, topic, enrollment, bookmark, progress, and assessment history is retained.</p>}
    {toast && <Toast message={toast} />}
    {validationIssues.length ? <PublicationIssues issues={validationIssues} /> : error && <div className="admin-alert" role="alert">{error}</div>}
    {nodeEditing && <EntityEditor
      title={`${nodeEditing.initial.id ? 'Edit' : 'Create'} ${nodeEditing.resource === 'modules' ? 'module' : 'topic'}`}
      fields={nodeEditing.resource === 'modules'
        ? [['title', 'Module title', 'text'], ['slug', 'Slug (auto-generated)', 'text'], ['description', 'Description', 'textarea'], ['display_order', 'Display order', 'number']]
        : [['title', 'Topic title', 'text'], ['slug', 'Slug (auto-generated)', 'text'], ['introduction', 'Introduction', 'textarea'], ['learning_objectives', 'Learning objectives', 'textarea'], ['estimated_read_time_minutes', 'Estimated read time (minutes)', 'number'], ['display_order', 'Display order', 'number'], ['requires_assessment', 'Requires assessment', 'checkbox']]}
      initial={nodeEditing.initial}
      onSave={saveNode}
      onClose={() => setNodeEditing(null)}
      busy={nodeBusy}
      fieldErrors={nodeFieldErrors}
      submitLabel={nodeEditing.initial.id ? 'Save Changes' : 'Create Draft'}
    />}
  </section>
}

function ImportSection({ onStatsChanged }) {
  const [file, setFile] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [preview, setPreview] = useState(null)
  const [previewing, setPreviewing] = useState(false)
  async function selectFile(selected) {
    setFile(selected)
    setPreview(null)
    setError('')
    if (!selected) return
    setPreviewing(true)
    try { setPreview(await adminService.cms.previewImportCourse(selected)) }
    catch (requestError) { setError(getRequestErrorMessage(requestError)) }
    finally { setPreviewing(false) }
  }
  async function importCourse(event) {
    event.preventDefault()
    if (!file) return
    setBusy(true)
    try {
      setResult(await adminService.cms.importCourse(file))
      setError('')
      await onStatsChanged?.()
    }
    catch (requestError) { setError(getRequestErrorMessage(requestError)) }
    finally { setBusy(false) }
  }
  const template = { format_version: 1, course: { title: 'Course title', slug: 'course-slug', category: 'category-slug', short_description: 'Short description', description: 'Detailed description', difficulty: 'BEGINNER', language: 'English', is_free: true, sequential_learning_enabled: true }, modules: [{ title: 'Module title', slug: 'module-slug', description: '', display_order: 1, topics: [] }] }
  function downloadCsvTemplate() {
    const csv = 'resource_type,title,slug,topic_slug,module_slug,description\ncourse,Course title,course-slug,,,"Short description"\nmodule,Module title,module-slug,,module-slug,\ntopic,Topic title,topic-slug,module-slug,module-slug,\n'
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'joduskills-curriculum-template.csv'
    anchor.click()
    URL.revokeObjectURL(url)
  }
  return <section><StudioBreadcrumbs items={[{ label: 'Courses', to: '/admin-dashboard/courses' }, { label: 'Import course' }]} /><PageHeader eyebrow="COURSE STUDIO" title="Import complete course" description="Preview and import a schema-compatible JSON curriculum as a new draft course." action={<div className="admin-header-actions"><button type="button" className="button button-outline" onClick={() => downloadJsonFile('joduskills-curriculum-template.json', template)}><FileJson size={16} /> JSON template</button><button type="button" className="button button-outline" onClick={downloadCsvTemplate}><FileText size={16} /> CSV template</button></div>} /><form className="admin-import-card" onSubmit={importCourse}><Upload size={30} /><h2>Upload curriculum JSON</h2><p>Maximum 50 MB, 150 topics, and 5,000 resources. Existing slugs are rejected and published content is never overwritten.</p><input type="file" accept=".json,application/json" onChange={(event) => selectFile(event.target.files?.[0] || null)} /><button type="submit" className="button button-primary" disabled={!file || busy || previewing || preview?.valid === false}>{busy ? 'Importing…' : 'Import draft curriculum'}</button></form>{previewing && <p className="admin-import-status">Validating curriculum…</p>}{preview && <div className={`admin-import-preview ${preview.valid ? 'valid' : 'invalid'}`}><h2>{preview.valid ? 'Import preview ready' : 'Import needs attention'}</h2><div>{Object.entries(preview.counts).map(([label, value]) => <span key={label}><strong>{value}</strong>{label}</span>)}</div>{preview.errors.length > 0 && <ul>{preview.errors.map((item) => <li key={item}>{item}</li>)}</ul>}{preview.warnings.length > 0 && <p>{preview.warnings.join(' ')}</p>}</div>}{error && <div className="admin-alert">{error}</div>}{result && <div className="admin-import-result"><h2>Import complete</h2><p>{result.course.title}</p><div>{Object.entries(result.counts).map(([label, value]) => <span key={label}><strong>{value}</strong>{label}</span>)}</div></div>}</section>
}

export function AssessmentSection() {
  const [topics, setTopics] = useState([])
  const [topicId, setTopicId] = useState('')
  const [error, setError] = useState('')
  useEffect(() => {
    adminService.cms.listAll('topics').then((data) => setTopics(listItems(data))).catch((requestError) => setError(requestError.message))
  }, [])
  return <section><PageHeader eyebrow="ASSESSMENT MANAGEMENT" title="Assessments" description="Select a topic and manage draft assessments with secure MCQ options." />{error && <div className="admin-alert">{error}</div>}<label className="admin-topic-selector">Topic<select value={topicId} onChange={(event) => setTopicId(event.target.value)}><option value="">Select topic</option>{topics.map((topic) => <option value={topic.id} key={topic.id}>{topic.title}</option>)}</select></label>{topicId ? <AssessmentManager topicId={topicId} /> : <div className="admin-empty"><ClipboardCheck size={28} /><h2>Select a topic</h2><p>Choose a topic to manage its assessments.</p></div>}</section>
}

function SimpleListSection({ endpoint, title, columns, description }) {
  const [rows, setRows] = useState([])
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    endpoint().then((data) => active && setRows(Array.isArray(data) ? data : data.programs || [])).catch((requestError) => active && setError(requestError.message))
    return () => { active = false }
  }, [endpoint])
  return <section><PageHeader eyebrow="OPERATIONS" title={title} description={description} />{error && <div className="admin-alert">{error}</div>}<DataTable columns={columns} rows={Array.isArray(rows) ? rows : []} /></section>
}

export default function AdminDashboardPage() {
  const { user, loading, logout } = useAuth()
  const location = useLocation()
  const courseListMatch = useMatch('/admin-dashboard/courses')
  const courseImportMatch = useMatch('/admin-dashboard/courses/import')
  const courseTopicsMatch = useMatch('/admin-dashboard/courses/:courseId')
  const moduleTopicsMatch = useMatch('/admin-dashboard/courses/:courseId/modules/:moduleId')
  const legacyTopicStudioMatch = useMatch('/admin-dashboard/courses/:courseId/modules/:moduleId/topics/:topicId')
  const topicStudioMatch = useMatch('/admin-dashboard/courses/:courseId/topics/:topicId')
  const section = location.pathname.replace(/^\/admin-dashboard\/?/, '').split('/')[0] || 'overview'
  const navigate = useNavigate()
  const [stats, setStats] = useState(null)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [error, setError] = useState('')
  const refreshStats = useCallback(async () => {
    try { setStats(await adminService.dashboard()) }
    catch (requestError) { setError(requestError.message) }
  }, [])
  useEffect(() => {
    if (user?.role !== 'ADMIN' && user?.role !== 'CONTENT_MANAGER') return
    let active = true
    adminService.dashboard()
      .then((data) => { if (active) setStats(data) })
      .catch((requestError) => { if (active) setError(requestError.message) })
    return () => { active = false }
  }, [user])
  const activeSection = useMemo(() => sections.find((item) => item.id === section) || sections[0], [section])
  if (!loading && user?.role !== 'ADMIN' && user?.role !== 'CONTENT_MANAGER') return <Navigate to={dashboardPathForRole(user?.role)} replace />
  function renderSection() {
    if (courseImportMatch) return <ImportSection onStatsChanged={refreshStats} />
    if (legacyTopicStudioMatch) {
      const { courseId, topicId } = legacyTopicStudioMatch.params
      return <Navigate to={`/admin-dashboard/courses/${courseId}/topics/${topicId}`} replace />
    }
    if (moduleTopicsMatch) return <Navigate to={`/admin-dashboard/courses/${moduleTopicsMatch.params.courseId}`} replace />
    if (topicStudioMatch) return <TopicStudioSection {...topicStudioMatch.params} onStatsChanged={refreshStats} />
    if (courseTopicsMatch) return <CourseTopicsSection {...courseTopicsMatch.params} onStatsChanged={refreshStats} />
    if (courseListMatch) return <CourseSection user={user} onCoursesChanged={refreshStats} />
    if (['builder', 'content', 'examples', 'interviews', 'exercises', 'assessments', 'materials', 'projects', 'import'].includes(section)) {
      return <Navigate to="/admin-dashboard/courses" replace />
    }
    if (section === 'overview') return <Overview stats={stats} />
    if (section === 'categories') return <CrudSection resource="categories" title="Categories" fields={[['name','Name','text'],['slug','Slug','text'],['description','Description','textarea'],['icon','Icon','text'],['display_order','Display order','number'],['is_active','Active','checkbox']]} columns={['name','slug','display_order','is_active','course_count']} description="Create and maintain course categories." />
    if (section === 'students') return <SimpleListSection endpoint={adminService.students} title="Students" columns={['username','name','email','qualification','is_active']} description="Review student accounts and account status." />
    if (section === 'internships') return <SimpleListSection endpoint={adminService.internships} title="Internship Programs" columns={['title','status','course']} description="Review published and draft internship programs." />
    if (section === 'enrollments') return <SimpleListSection endpoint={adminService.enrollments} title="Enrollments" columns={['student','program','plan','status','mentor']} description="Monitor internship enrollment state." />
    if (section === 'mentors') return <SimpleListSection endpoint={adminService.mentors} title="Mentors" columns={['name','email','expertise','programs']} description="Review mentor assignments." />
    if (section === 'payments') return <SimpleListSection endpoint={adminService.payments} title="Payments" columns={['student','program','amount','status','provider','provider_payment_id']} description="Review server-verified payment records." />
    if (section === 'certificates') return <SimpleListSection endpoint={adminService.certificates} title="Certificates" columns={['student','program','certificate_number','status','issued_at']} description="Review certificate issuance and revocation status." />
    if (section === 'audit') return <SimpleListSection endpoint={adminService.audit} title="Audit Logs" columns={['created_at','actor','action','entity_type','entity_id']} description="Review administrative create, update, publish, import, and export actions." />
    if (section === 'courses') return <CourseSection user={user} onCoursesChanged={refreshStats} />
    return <Overview stats={stats} />
  }
  return <div className="admin-cms-shell"><aside className={`admin-cms-sidebar ${sidebarOpen ? 'open' : ''}`}><div className="admin-cms-brand"><img src="/brand-assets/logo.webp.png" alt="" /><div><strong>JoduSkills</strong><span>Administration</span></div><button type="button" aria-label="Close admin menu" onClick={() => setSidebarOpen(false)}><X size={18} /></button></div><nav>{sections.map(({ id, label, Icon }) => <button type="button" className={section === id ? 'active' : ''} key={id} onClick={() => { navigate(`/admin-dashboard/${id}`); setSidebarOpen(false) }}><Icon size={17} /><span>{label}</span></button>)}</nav></aside>{sidebarOpen && <button type="button" className="admin-cms-scrim" aria-label="Close admin menu" onClick={() => setSidebarOpen(false)} />}<main>    <header className="admin-cms-topbar"><button type="button" aria-label="Open admin menu" onClick={() => setSidebarOpen(true)}><Menu size={19} /></button><span>{activeSection.label}</span><div><span>{user?.username || 'Administrator'}</span><span className="admin-role">{user?.role}</span><button type="button" className="admin-topbar-logout" onClick={async () => { try { await logout() } finally { navigate('/admin-login', { replace: true }) } }}>Log out</button></div></header><div className="admin-cms-content">{error && <div className="admin-alert">{error}</div>}{renderSection()}</div></main></div>
}
