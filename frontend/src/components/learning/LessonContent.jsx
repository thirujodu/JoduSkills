import { Suspense } from 'react'
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  CircleAlert,
  Lightbulb,
  Target,
  TerminalSquare,
  Wrench,
} from 'lucide-react'

import CodeBlock from './CodeBlock'
import sanitizeRichText from '../../utils/sanitizeRichText'

const blockStyles = {
  LEARNING_OBJECTIVES: { Icon: Target, className: 'objectives-card', label: 'Learning objectives' },
  INTRODUCTION: { Icon: BookOpen, className: 'introduction-card', label: 'Introduction' },
  DEFINITION: { Icon: Lightbulb, className: 'definition-card', label: 'Definition' },
  SYNTAX: { Icon: TerminalSquare, className: 'syntax-card', label: 'Syntax' },
  REAL_WORLD: { Icon: Wrench, className: 'real-world-card', label: 'Real-world application' },
  COMMON_MISTAKE: { Icon: AlertTriangle, className: 'mistake-card', label: 'Common mistake' },
  BEST_PRACTICE: { Icon: CheckCircle2, className: 'practice-card', label: 'Best practices' },
  IMPORTANT: { Icon: CircleAlert, className: 'important-card', label: 'Important note' },
  SUMMARY: { Icon: BookOpen, className: 'summary-card', label: 'Summary' },
}

function classifyBlock(block) {
  const heading = (block.heading || '').toLowerCase()
  if (heading.includes('learning objective')) return 'LEARNING_OBJECTIVES'
  if (heading.includes('introduction')) return 'INTRODUCTION'
  if (heading.includes('definition')) return 'DEFINITION'
  if (heading.includes('syntax')) return 'SYNTAX'
  if (heading.includes('real-world') || heading.includes('application')) return 'REAL_WORLD'
  if (heading.includes('common mistake') || heading.includes('mistake')) return 'COMMON_MISTAKE'
  if (heading.includes('best practice') || heading.includes('tip')) return 'BEST_PRACTICE'
  if (heading.includes('important') || heading.includes('note')) return 'IMPORTANT'
  if (heading.includes('summary') || heading.includes('takeaway')) return 'SUMMARY'
  if (block.block_type === 'DEFINITION') return 'DEFINITION'
  if (block.block_type === 'SYNTAX') return 'SYNTAX'
  if (block.block_type === 'WARNING' || block.block_type === 'NOTE') return 'IMPORTANT'
  if (block.block_type === 'TIP') return 'BEST_PRACTICE'
  if (block.block_type === 'SUMMARY') return 'SUMMARY'
  return 'DEFAULT'
}

function listItems(block) {
  const structured = block.structured_data || {}
  if (Array.isArray(structured.items)) return structured.items
  return (block.body || '').split(/\r?\n/).filter(Boolean)
}

function safeHttpUrl(value) {
  try {
    const url = new URL(value)
    return ['http:', 'https:'].includes(url.protocol) ? url.href : ''
  } catch {
    return ''
  }
}

function codeLabel(block) {
  const language = block.programming_language || 'text'
  return `${language}.${language.toLowerCase() === 'python' ? 'py' : 'txt'}`
}

function BlockCard({ block }) {
  const kind = classifyBlock(block)
  const config = blockStyles[kind]
  const Icon = config?.Icon
  const structured = block.structured_data || {}
  const editorType = structured.editor_type
  const rows = Array.isArray(structured.rows) ? structured.rows : []
  const items = listItems(block)
  const isList = ['BULLET_LIST', 'NUMBERED_LIST'].includes(block.block_type)

  if (editorType === 'divider') {
    return <hr className="lesson-content-divider" id={`block-${block.id}`} />
  }

  if (editorType === 'heading' || block.block_type === 'HEADING') {
    const level = Math.min(3, Math.max(1, Number(structured.heading_level) || 2))
    const Heading = `h${level}`
    return <section className="lesson-document-heading" id={`block-${block.id}`}><Heading>{block.heading || block.body}</Heading></section>
  }

  if (editorType === 'quote') {
    return <blockquote className="lesson-document-quote" id={`block-${block.id}`}>{block.body}</blockquote>
  }

  if (['info', 'warning', 'success'].includes(editorType)) {
    return (
      <aside className={`lesson-document-callout ${editorType}`} id={`block-${block.id}`}>
        {block.heading && <strong>{block.heading}</strong>}
        {block.body && <p>{block.body}</p>}
      </aside>
    )
  }

  if (editorType === 'attachment') {
    const href = safeHttpUrl(structured.url)
    return (
      <div className="lesson-document-attachment" id={`block-${block.id}`}>
        {href
          ? <a href={href} target="_blank" rel="noreferrer">{structured.title || block.heading || block.body || 'Open attachment'}</a>
          : <span>{structured.title || block.heading || block.body || 'Attachment link not set'}</span>}
      </div>
    )
  }

  if (editorType === 'rich_text') {
    return <div className="lesson-rich-text" id={`block-${block.id}`} dangerouslySetInnerHTML={{ __html: sanitizeRichText(block.body) }} />
  }

  if (kind === 'LEARNING_OBJECTIVES') {
    return (
      <section className="lesson-section lesson-objectives" id={`block-${block.id}`}>
        <div className="lesson-section-heading"><span><Target size={20} /></span><div><small>LEARN THIS LESSON</small><h2>{block.heading || 'Learning objectives'}</h2></div></div>
        <ul>{items.map((item, index) => <li key={`${item}-${index}`}><CheckCircle2 size={18} /><span>{String(item)}</span></li>)}</ul>
      </section>
    )
  }

  if (config) {
    return (
      <section className={`lesson-section ${config.className}`} id={`block-${block.id}`}>
        <div className="lesson-section-heading"><span><Icon size={20} /></span><div><small>{config.label.toUpperCase()}</small><h2>{block.heading || config.label}</h2></div></div>
        {block.body && <p>{block.body}</p>}
        {block.source_code && <Suspense fallback={<div className="code-example-loading">Loading code…</div>}><CodeBlock code={block.source_code} language={block.programming_language || 'text'} label={codeLabel(block)} /></Suspense>}
        {block.expected_output && <div className="lesson-output"><span>EXPECTED OUTPUT</span><code>{block.expected_output}</code></div>}
      </section>
    )
  }

  return (
    <section className="lesson-section lesson-default-card" id={`block-${block.id}`}>
      {block.heading && <h2>{block.heading}</h2>}
      {block.body && !isList && <p>{block.body}</p>}
      {(block.image_url || safeHttpUrl(structured.url)) && <img src={block.image_url || safeHttpUrl(structured.url)} alt={block.image_alt_text || ''} />}
      {block.block_type === 'BULLET_LIST' && items.length > 0 && <ul className="lesson-bullet-list">{items.map((item, index) => <li key={`${item}-${index}`}>{String(item)}</li>)}</ul>}
      {block.block_type === 'NUMBERED_LIST' && items.length > 0 && <ol>{items.map((item, index) => <li key={`${item}-${index}`}>{String(item)}</li>)}</ol>}
      {block.block_type === 'TABLE' && Array.isArray(structured.headers) && (
        <div className="table-responsive"><table><thead><tr>{structured.headers.map((header, index) => <th key={index}>{String(header)}</th>)}</tr></thead><tbody>{rows.map((row, rowIndex) => <tr key={rowIndex}>{(Array.isArray(row) ? row : []).map((cell, cellIndex) => <td key={cellIndex}>{String(cell ?? '')}</td>)}</tr>)}</tbody></table></div>
      )}
      {block.source_code && <Suspense fallback={<div className="code-example-loading">Loading code…</div>}><CodeBlock code={block.source_code} language={block.programming_language || 'text'} label={codeLabel(block)} /></Suspense>}
      {block.expected_output && <div className="lesson-output"><span>EXPECTED OUTPUT</span><code>{block.expected_output}</code></div>}
    </section>
  )
}

export default function LessonContent({ blocks }) {
  if (!blocks?.length) return <div className="lesson-empty-state"><BookOpen size={24} /><h2>Lesson content is not published yet</h2><p>Choose another lesson or check back when the author publishes this topic.</p></div>
  return <div className="lesson-content-stack">{blocks.map((block) => <BlockCard block={block} key={block.id} />)}</div>
}
