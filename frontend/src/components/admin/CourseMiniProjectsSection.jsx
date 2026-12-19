import { useCallback, useEffect, useMemo, useState } from 'react'
import { ArrowDown, ArrowUp, Eye, FileJson, Pencil, Plus, Search, Send, Trash2, Upload, X } from 'lucide-react'
import { adminService } from '../../services/api'
import MiniProjectThumbnail from '../MiniProjectThumbnail'
import CodeBlock from '../learning/CodeBlock'

const difficulties = ['BEGINNER', 'INTERMEDIATE', 'ADVANCED']
const PROJECT_JSON_FORMAT = 'joduskills-mini-project'

function listItems(data) {
  return Array.isArray(data) ? data : data?.results || []
}

function lines(value) {
  return Array.isArray(value) ? value.join('\n') : ''
}

function namedAssetLines(assets, label) {
  return Array.isArray(assets)
    ? assets.map((asset) => `${asset[label] || ''} | ${asset.url || ''}`).join('\n')
    : ''
}

function parseLines(value) {
  return value.split(/\r?\n/).map((line) => line.trim()).filter(Boolean)
}

function parseNamedAssets(value, label) {
  return parseLines(value).map((line) => {
    const splitAt = line.indexOf('|')
    return {
      [label]: splitAt < 0 ? '' : line.slice(0, splitAt).trim(),
      url: (splitAt < 0 ? line : line.slice(splitAt + 1)).trim(),
    }
  })
}

function projectValues(project) {
  const content = { ...project, ...(project?.draft_content || {}) }
  return {
    title: content.title || '',
    slug: content.slug || '',
    description: content.description || '',
    difficulty: content.difficulty || 'BEGINNER',
    estimated_duration: content.estimated_duration ?? 0,
    overview: content.overview || content.problem_statement || '',
    skills_required: lines(content.skills_required),
    technologies: lines(content.technologies),
    learning_objectives: lines(content.learning_objectives),
    requirements: lines(content.requirements),
    instructions: content.instructions || '',
    source_code: content.source_code || '',
    expected_result: content.expected_result || '',
    screenshots: namedAssetLines(content.screenshots, 'caption'),
    attachments: namedAssetLines(content.attachments, 'title'),
    sample_solution: content.sample_solution || '',
    additional_challenges: lines(content.additional_challenges),
    topic: String(Object.hasOwn(project?.draft_content || {}, 'topic')
      ? project.draft_content.topic || ''
      : project?.topic || ''),
    thumbnail_url: project?.draft_thumbnail_url || content.thumbnail_url || '',
    thumbnail: null,
    problem_statement: content.problem_statement || '',
  }
}

function importedProject(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    throw new Error('The JSON file must contain an object.')
  }
  if (data.format && data.format !== PROJECT_JSON_FORMAT) {
    throw new Error(`Unsupported project format: ${data.format}`)
  }
  if (data.format_version && data.format_version !== 1) {
    throw new Error(`Unsupported project JSON version: ${data.format_version}`)
  }
  const content = data.project || data
  if (!content || typeof content !== 'object' || Array.isArray(content)) {
    throw new Error('The project field must contain an object.')
  }
  const listText = (value) => Array.isArray(value) ? value.join('\n') : String(value || '')
  const assetText = (value, label) => namedAssetLines(value, label)
  return {
    title: content.title || '',
    slug: content.slug || '',
    description: content.description || '',
    difficulty: difficulties.includes(content.difficulty) ? content.difficulty : 'BEGINNER',
    estimated_duration: content.estimated_duration ?? content.estimated_duration_minutes ?? 0,
    overview: content.overview || content.problem_statement || '',
    skills_required: listText(content.skills_required),
    technologies: listText(content.technologies),
    learning_objectives: listText(content.learning_objectives),
    requirements: listText(content.requirements),
    instructions: Array.isArray(content.instructions)
      ? content.instructions.join('\n')
      : Array.isArray(content.implementation_steps)
        ? content.implementation_steps.join('\n')
        : String(content.instructions || ''),
    source_code: content.source_code || '',
    expected_result: content.expected_result || content.expected_output || '',
    screenshots: assetText(content.screenshots, 'caption'),
    attachments: assetText(content.attachments, 'title'),
    sample_solution: content.sample_solution || '',
    additional_challenges: listText(content.additional_challenges),
    thumbnail_url: '',
    thumbnail: null,
  }
}

function pastedProjectContent(value) {
  try {
    return JSON.parse(value)
  } catch (requestError) {
    if (!(requestError instanceof SyntaxError)) throw requestError
  }

  const sections = {}
  let heading = ''
  for (const line of value.split(/\r?\n/)) {
    const match = line.match(/^#{1,2}\s+(.+?)\s*#*$/)
    if (match) {
      const headingText = match[1].trim()
      heading = headingText.toLowerCase().replace(/[^a-z0-9 ]/g, '')
      if (line.startsWith('# ') && !['title', 'project title'].includes(heading)) {
        heading = 'title'
        sections[heading] = [headingText]
        continue
      }
      sections[heading] = []
    } else if (heading) {
      sections[heading].push(line)
    }
  }
  if (!Object.keys(sections).length) {
    throw new Error('Paste JSON or Markdown using headings such as # Title, ## Requirements and ## Implementation steps.')
  }

  const section = (...names) => names.map((name) => sections[name]).find(Boolean)?.join('\n').trim() || ''
  const textList = (...names) => section(...names).split(/\r?\n/).map((line) => line.replace(/^\s*(?:[-*]|\d+[.)])\s+/, '').trim()).filter(Boolean)
  const sourceCode = section('source code', 'code example').replace(/^```[^\r\n]*\r?\n([\s\S]*?)\r?\n```$/, '$1')
  const durationText = section('estimated duration', 'estimated duration minutes').match(/\d+/)?.[0]
  return {
    format: PROJECT_JSON_FORMAT,
    format_version: 1,
    project: {
      title: section('title', 'project title'),
      description: section('short description', 'description'),
      overview: section('project overview', 'overview'),
      difficulty: section('difficulty').toUpperCase(),
      estimated_duration: durationText ? Number(durationText) : 0,
      skills_required: textList('skills required', 'skills'),
      technologies: textList('technologies and tools', 'technologies'),
      learning_objectives: textList('learning objectives', 'objectives'),
      requirements: textList('project requirements', 'requirements'),
      instructions: textList('implementation steps', 'steps'),
      source_code: sourceCode,
      expected_result: section('expected output', 'expected result'),
      screenshots: parseNamedAssets(section('screenshots'), 'caption'),
      attachments: parseNamedAssets(section('attachments'), 'title'),
      sample_solution: section('sample solution'),
      additional_challenges: textList('additional challenges', 'challenges'),
    },
  }
}

function ProjectPreview({ project }) {
  const steps = String(project.instructions || '').split(/\r?\n/).filter((step) => step.trim())
  const requirements = Array.isArray(project.requirements) ? project.requirements : parseLines(project.requirements || '')
  return <section className="admin-project-preview" aria-label={`${project.title || 'Project'} preview`}>
    <span className="eyebrow">PROJECT PREVIEW</span>
    {project.thumbnail_url && (project.id
      ? <MiniProjectThumbnail projectId={project.id} admin draft={Boolean(project.draft_thumbnail_url)} className="admin-project-thumbnail-preview" alt="" />
      : <img className="admin-project-thumbnail-preview" src={project.thumbnail_url} alt="" />)}
    <h3>{project.title || 'Untitled project'}</h3>
    <p>{project.description || 'No description provided.'}</p>
    {project.overview && <><h4>Project overview</h4><p>{project.overview}</p></>}
    {project.prerequisite_topic?.title && <p><strong>Prerequisite topic:</strong> {project.prerequisite_topic.title}</p>}
    {project.skills_required?.length > 0 && <><h4>Skills required</h4><ul>{project.skills_required.map((skill, index) => <li key={`${skill}-${index}`}>{skill}</li>)}</ul></>}
    {project.learning_objectives?.length > 0 && <><h4>Learning objectives</h4><ul>{project.learning_objectives.map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}</ul></>}
    {requirements.length > 0 && <><h4>Requirements</h4><ul>{requirements.map((requirement, index) => <li key={`${requirement}-${index}`}>{requirement}</li>)}</ul></>}
    {steps.length > 0 && <><h4>Implementation steps</h4><ol>{steps.map((step, index) => <li key={`${step}-${index}`}>{step}</li>)}</ol></>}
    {project.source_code && <><h4>Source code</h4><CodeBlock code={project.source_code} language={project.technologies?.[0] || 'python'} label="project-example" /></>}
    {project.expected_result && <><h4>Expected output</h4><pre><code>{project.expected_result}</code></pre></>}
    {project.screenshots?.length > 0 && <><h4>Screenshots</h4><div className="admin-project-assets">{project.screenshots.map((asset) => <a href={asset.url} key={asset.url} target="_blank" rel="noreferrer"><img src={asset.url} alt={asset.caption || 'Project screenshot'} />{asset.caption}</a>)}</div></>}
    {project.attachments?.length > 0 && <><h4>Attachments</h4><ul>{project.attachments.map((asset) => <li key={asset.url}><a href={asset.url} target="_blank" rel="noreferrer">{asset.title || asset.url}</a></li>)}</ul></>}
    {project.sample_solution && <><h4>Sample solution</h4><details><summary>Show sample solution</summary><pre><code>{project.sample_solution}</code></pre></details></>}
    {project.additional_challenges?.length > 0 && <><h4>Additional challenges</h4><ul>{project.additional_challenges.map((challenge, index) => <li key={`${challenge}-${index}`}>{challenge}</li>)}</ul></>}
  </section>
}

function ProjectEditor({ courseId, project, topics, onSave, onClose, busy, error }) {
  const [values, setValues] = useState(() => projectValues(project))
  const [previewing, setPreviewing] = useState(false)
  const [jsonText, setJsonText] = useState('')
  const [importError, setImportError] = useState('')
  const [dirty, setDirty] = useState(false)
  const [localThumbnailSource, setLocalThumbnailSource] = useState('')
  useEffect(() => {
    return () => {
      if (localThumbnailSource) URL.revokeObjectURL(localThumbnailSource)
    }
  }, [localThumbnailSource])
  const update = (key, value) => {
    setDirty(true)
    setValues((current) => ({ ...current, [key]: value }))
  }
  const selectThumbnail = (file) => {
    if (localThumbnailSource) URL.revokeObjectURL(localThumbnailSource)
    setLocalThumbnailSource(file ? URL.createObjectURL(file) : '')
    update('thumbnail', file)
  }

  function close() {
    if (dirty && !window.confirm('Discard unsaved project changes?')) return
    onClose()
  }

  function toPayload() {
    return {
      course: Number(courseId),
      topic: values.topic ? Number(values.topic) : null,
      title: values.title.trim(),
      slug: values.slug.trim(),
      description: values.description.trim(),
      overview: values.overview,
      problem_statement: values.problem_statement,
      difficulty: values.difficulty,
      estimated_duration: Number(values.estimated_duration) || 0,
      skills_required: parseLines(values.skills_required),
      technologies: parseLines(values.technologies),
      learning_objectives: parseLines(values.learning_objectives),
      requirements: parseLines(values.requirements),
      instructions: values.instructions,
      source_code: values.source_code,
      expected_result: values.expected_result,
      screenshots: parseNamedAssets(values.screenshots, 'caption'),
      attachments: parseNamedAssets(values.attachments, 'title'),
      sample_solution: values.sample_solution,
      additional_challenges: parseLines(values.additional_challenges),
      display_order: project?.display_order || 0,
      ...(values.thumbnail instanceof File ? { thumbnail: values.thumbnail } : {}),
    }
  }

  function handleSave(publishAfterSave) {
    if (!values.title.trim()) {
      setImportError('Enter a project title before saving.')
      return
    }
    setImportError('')
    onSave(toPayload(), publishAfterSave)
  }

  function applyImportedJson(data) {
    try {
      setValues((current) => ({ ...current, ...importedProject(data) }))
      setDirty(true)
      setImportError('')
    } catch (requestError) {
      setImportError(requestError.message || 'The project JSON could not be imported.')
    }
  }

  async function importFile(event) {
    const file = event.target.files?.[0]
    if (!file) return
    try {
      applyImportedJson(JSON.parse(await file.text()))
    } catch (requestError) {
      setImportError(requestError instanceof SyntaxError
        ? 'The selected file is not valid JSON.'
        : requestError.message || 'The project JSON could not be imported.')
    } finally {
      event.target.value = ''
    }
  }

  function usePastedJson() {
    try {
      applyImportedJson(pastedProjectContent(jsonText))
    } catch (requestError) {
      setImportError(requestError.message || 'The pasted project content could not be loaded.')
    }
  }

  const previewProject = {
    ...values,
    id: project?.id,
    draft_thumbnail_url: project?.draft_thumbnail_url,
    requirements: parseLines(values.requirements),
    skills_required: parseLines(values.skills_required),
    learning_objectives: parseLines(values.learning_objectives),
    technologies: parseLines(values.technologies),
    additional_challenges: parseLines(values.additional_challenges),
    screenshots: parseNamedAssets(values.screenshots, 'caption'),
    attachments: parseNamedAssets(values.attachments, 'title'),
    thumbnail_url: localThumbnailSource || values.thumbnail_url,
    prerequisite_topic: topics.find((topic) => String(topic.id) === values.topic) || null,
  }

  return <div className="admin-modal-backdrop">
    <section className="admin-modal admin-project-editor-modal" role="dialog" aria-modal="true" aria-labelledby="mini-project-editor-title">
      <header><div><span className="eyebrow">COURSE MINI PROJECT</span><h2 id="mini-project-editor-title">{project ? 'Edit mini project' : 'Create mini project'}</h2></div><button type="button" className="icon-button" aria-label="Close project editor" onClick={close}><X size={18} /></button></header>
      <div className="admin-project-json-tools">
        <label className="button button-outline"><Upload size={14} /> Import project JSON<input type="file" accept=".json,application/json" onChange={importFile} /></label>
        <a className="button button-outline" href={`data:application/json;charset=utf-8,${encodeURIComponent(JSON.stringify({ format: PROJECT_JSON_FORMAT, format_version: 1, project: { title: '', description: '', overview: '', difficulty: 'BEGINNER', estimated_duration: 0, skills_required: [], learning_objectives: [], requirements: [], instructions: [], source_code: '', expected_result: '', screenshots: [], attachments: [], sample_solution: '', additional_challenges: [] } }, null, 2))}`} download="mini-project-template.json"><FileJson size={14} /> JSON template</a>
      </div>
      <details className="admin-project-paste-json">
        <summary>Paste complete project content</summary>
        <textarea rows="7" value={jsonText} onChange={(event) => setJsonText(event.target.value)} aria-label="Paste project content" placeholder={'# Title\n## Description\n## Project overview\n## Requirements\n- Requirement\n## Implementation steps\n1. First step\n## Source code\n```python\nprint("example")\n```'} />
        <button type="button" className="button button-outline" onClick={usePastedJson}>Load pasted content</button>
      </details>
      <form onSubmit={(event) => event.preventDefault()}>
        <div className="admin-form-grid">
          <label>Title<input required value={values.title} onChange={(event) => update('title', event.target.value)} /></label>
          <label>Slug (optional)<input value={values.slug} onChange={(event) => update('slug', event.target.value)} /></label>
          <label className="admin-rich-text">Short description<textarea required rows={3} value={values.description} onChange={(event) => update('description', event.target.value)} /></label>
          <label>Difficulty<select value={values.difficulty} onChange={(event) => update('difficulty', event.target.value)}>{difficulties.map((difficulty) => <option value={difficulty} key={difficulty}>{difficulty[0]}{difficulty.slice(1).toLowerCase()}</option>)}</select></label>
          <label>Estimated duration (minutes)<input type="number" min="0" value={values.estimated_duration} onChange={(event) => update('estimated_duration', event.target.value)} /></label>
          <label>Prerequisite topic (optional)<select value={values.topic} onChange={(event) => update('topic', event.target.value)}><option value="">No prerequisite</option>{topics.map((topic) => <option value={topic.id} key={topic.id}>{topic.title}</option>)}</select></label>
          <label className="admin-rich-text">Optional thumbnail<input type="file" accept="image/*" onChange={(event) => selectThumbnail(event.target.files?.[0] || null)} />{localThumbnailSource ? <img className="admin-project-thumbnail-preview" src={localThumbnailSource} alt="Selected project thumbnail" /> : project?.id && values.thumbnail_url ? <MiniProjectThumbnail projectId={project.id} admin draft={Boolean(project.draft_thumbnail_url)} className="admin-project-thumbnail-preview" alt="Current project thumbnail" /> : null}</label>
          <label className="admin-rich-text">Project overview<textarea rows={4} value={values.overview} onChange={(event) => update('overview', event.target.value)} /></label>
          <label className="admin-rich-text">Skills required (one per line)<textarea rows={3} value={values.skills_required} onChange={(event) => update('skills_required', event.target.value)} /></label>
          <label className="admin-rich-text">Technologies and tools (one per line)<textarea rows={3} value={values.technologies} onChange={(event) => update('technologies', event.target.value)} /></label>
          <label className="admin-rich-text">Learning objectives (one per line)<textarea rows={3} value={values.learning_objectives} onChange={(event) => update('learning_objectives', event.target.value)} /></label>
          <label className="admin-rich-text">Project requirements (one per line)<textarea rows={4} value={values.requirements} onChange={(event) => update('requirements', event.target.value)} /></label>
          <label className="admin-rich-text">Implementation steps (one per line)<textarea rows={5} value={values.instructions} onChange={(event) => update('instructions', event.target.value)} /></label>
          <label className="admin-rich-text">Source code<textarea className="admin-project-code" rows={8} value={values.source_code} onChange={(event) => update('source_code', event.target.value)} /></label>
          <label className="admin-rich-text">Expected output<textarea className="admin-project-code" rows={4} value={values.expected_result} onChange={(event) => update('expected_result', event.target.value)} /></label>
          <label className="admin-rich-text">Screenshots (caption | HTTP(S) URL, one per line)<textarea rows={3} value={values.screenshots} onChange={(event) => update('screenshots', event.target.value)} /></label>
          <label className="admin-rich-text">Attachments (title | HTTP(S) URL, one per line)<textarea rows={3} value={values.attachments} onChange={(event) => update('attachments', event.target.value)} /></label>
          <label className="admin-rich-text">Sample solution<textarea className="admin-project-code" rows={6} value={values.sample_solution} onChange={(event) => update('sample_solution', event.target.value)} /></label>
          <label className="admin-rich-text">Additional challenges (one per line)<textarea rows={3} value={values.additional_challenges} onChange={(event) => update('additional_challenges', event.target.value)} /></label>
        </div>
        {(importError || error) && <div className="admin-alert" role="alert">{importError || error}</div>}
        {previewing && <ProjectPreview project={previewProject} />}
        <footer>
          <button type="button" className="button button-outline" onClick={() => setPreviewing((current) => !current)}><Eye size={14} /> {previewing ? 'Hide preview' : 'Preview'}</button>
          <button type="button" className="button button-outline" onClick={close}>Cancel</button>
          <button type="button" className="button button-outline" disabled={busy} onClick={() => handleSave(false)}>{busy ? 'Saving…' : 'Save draft'}</button>
          <button type="button" className="button button-primary" disabled={busy} onClick={() => handleSave(true)}>{busy ? 'Publishing…' : project?.is_published && !project?.has_draft_changes ? 'Publish updates' : 'Publish'}</button>
        </footer>
      </form>
    </section>
  </div>
}

export default function CourseMiniProjectsSection({ courseId, archived }) {
  const [projects, setProjects] = useState([])
  const [topics, setTopics] = useState([])
  const [editing, setEditing] = useState(null)
  const [previewId, setPreviewId] = useState(null)
  const [search, setSearch] = useState('')
  const [difficulty, setDifficulty] = useState('ALL')
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [toast, setToast] = useState('')

  const load = useCallback(async () => {
    try {
      const [projectData, topicData] = await Promise.all([
        adminService.cms.listAll('projects', { course: Number(courseId) }),
        adminService.cms.courseTopics(Number(courseId)),
      ])
      setProjects(listItems(projectData))
      setTopics(listItems(topicData))
      setError('')
    } catch (requestError) {
      setError(requestError.message || 'Mini projects could not be loaded.')
    } finally {
      setLoading(false)
    }
  }, [courseId])

  useEffect(() => {
    const timer = window.setTimeout(load, 0)
    return () => window.clearTimeout(timer)
  }, [load])

  const visibleProjects = useMemo(() => projects.filter((project) => {
    const content = { ...project, ...(project.draft_content || {}) }
    return (difficulty === 'ALL' || content.difficulty === difficulty)
      && `${content.title || ''} ${content.description || ''}`.toLowerCase().includes(search.trim().toLowerCase())
  }), [projects, search, difficulty])

  async function save(payload, publishAfterSave) {
    setBusy(true)
    setFormError('')
    try {
      const saved = editing?.id
        ? await adminService.cms.update('projects', editing.id, payload)
        : await adminService.cms.create('projects', payload)
      if (publishAfterSave) {
        await adminService.cms.action('projects', saved.id, 'publish')
      }
      setEditing(null)
      setToast(publishAfterSave ? 'Mini project saved and published.' : editing?.id ? 'Mini project draft saved.' : 'Mini project saved as a draft.')
      await load()
    } catch (requestError) {
      const data = requestError.data
      setFormError(typeof data === 'object'
        ? Object.entries(data).map(([field, messages]) => `${field}: ${Array.isArray(messages) ? messages.join(' ') : String(messages)}`).join(' ')
        : requestError.message || 'Mini project could not be saved.')
    } finally {
      setBusy(false)
    }
  }

  async function togglePublication(project) {
    try {
      const publish = !project.is_published || project.has_draft_changes
      await adminService.cms.action('projects', project.id, publish ? 'publish' : 'unpublish')
      setToast(publish ? 'Mini project changes published.' : 'Mini project unpublished.')
      await load()
    } catch (requestError) {
      setError(requestError.message || 'Mini project publication could not be updated.')
    }
  }

  async function remove(project) {
    if (!window.confirm(`Delete "${project.title}"?`)) return
    try {
      await adminService.cms.delete('projects', project.id)
      setToast('Mini project deleted.')
      if (previewId === project.id) setPreviewId(null)
      await load()
    } catch (requestError) {
      setError(requestError.message || 'Mini project could not be deleted.')
    }
  }

  async function moveProject(project, direction) {
    const index = projects.findIndex((item) => item.id === project.id)
    const target = index + direction
    if (index < 0 || target < 0 || target >= projects.length) return
    const next = [...projects]
    ;[next[index], next[target]] = [next[target], next[index]]
    try {
      await adminService.cms.reorder('projects', Number(courseId), next.map((item) => item.id))
      setProjects(next)
      setToast('Mini project order saved.')
    } catch (requestError) {
      setError(requestError.message || 'Mini project order could not be saved.')
    }
  }

  return <section className="admin-studio-panel">
    <header className="admin-studio-panel-heading">
      <div><h2>Mini Projects</h2><p>{loading ? 'Loading project count…' : `${projects.length} total · ${projects.filter((project) => project.is_published).length} published · ${projects.filter((project) => !project.is_published).length} drafts`}. Projects are optional and do not belong to every topic.</p></div>
      <button type="button" className="button button-primary" disabled={archived} onClick={() => { setFormError(''); setEditing({}) }}><Plus size={15} /> Add project</button>
    </header>
    {toast && <div className="admin-toast" role="status">{toast}</div>}
    {error && <div className="admin-alert" role="alert">{error}</div>}
    <div className="admin-project-filters">
      <label><Search size={15} /><input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search projects" aria-label="Search projects" /></label>
      <select value={difficulty} onChange={(event) => setDifficulty(event.target.value)} aria-label="Filter by difficulty">
        <option value="ALL">All difficulties</option>{difficulties.map((item) => <option value={item} key={item}>{item[0]}{item.slice(1).toLowerCase()}</option>)}
      </select>
    </div>
    {loading ? <div className="admin-skeleton" /> : visibleProjects.length
      ? <div className="admin-document-list">{visibleProjects.map((project) => {
        const index = projects.findIndex((item) => item.id === project.id)
        const content = { ...project, ...(project.draft_content || {}) }
        const prerequisiteId = Object.hasOwn(project.draft_content || {}, 'topic') ? project.draft_content.topic : project.topic
        return <article className="admin-document-row admin-project-row" key={project.id}>
          <div className="admin-project-row-copy"><strong>{content.title}</strong><small>{content.difficulty} · {content.estimated_duration || 0} min · {prerequisiteId ? `Prerequisite: ${topics.find((topic) => topic.id === Number(prerequisiteId))?.title || 'Topic'}` : 'No prerequisite'} · {content.requirements?.length || 0} requirements</small></div>
          <span className={`admin-status status-${project.is_published ? 'published' : 'draft'}`}>{project.is_published ? project.has_draft_changes ? 'PUBLISHED · DRAFT CHANGES' : 'PUBLISHED' : 'DRAFT'}</span>
          <div className="admin-folder-actions">
            <button type="button" disabled={search.trim() !== '' || difficulty !== 'ALL' || index === 0} aria-label={`Move ${content.title} up`} onClick={() => moveProject(project, -1)}><ArrowUp size={14} /></button>
            <button type="button" disabled={search.trim() !== '' || difficulty !== 'ALL' || index === projects.length - 1} aria-label={`Move ${content.title} down`} onClick={() => moveProject(project, 1)}><ArrowDown size={14} /></button>
            <button type="button" onClick={() => setPreviewId(previewId === project.id ? null : project.id)} aria-expanded={previewId === project.id}><Eye size={14} /> Preview</button>
            <button type="button" disabled={archived} onClick={() => { setFormError(''); setEditing(project) }}><Pencil size={14} /> Edit</button>
            <button type="button" disabled={archived} onClick={() => togglePublication(project)}><Send size={14} /> {project.is_published ? project.has_draft_changes ? 'Publish updates' : 'Unpublish' : 'Publish'}</button>
            <button type="button" className="danger" disabled={archived} onClick={() => remove(project)}><Trash2 size={14} /> Delete</button>
          </div>
          {previewId === project.id && <ProjectPreview project={{
            ...content,
            prerequisite_topic: topics.find((topic) => topic.id === Number(prerequisiteId)) || null,
          }} />}
        </article>
      })}</div>
      : <div className="admin-studio-empty"><Eye size={26} /><h3>{projects.length ? 'No matching projects' : 'No mini projects yet'}</h3><p>{projects.length ? 'Adjust the search or difficulty filter.' : 'Create an optional project for this course. No project is required for a topic.'}</p></div>}
    {editing && <ProjectEditor
      courseId={courseId}
      project={editing.id ? editing : null}
      topics={topics}
      onSave={save}
      onClose={() => setEditing(null)}
      busy={busy}
      error={formError}
    />}
  </section>
}
