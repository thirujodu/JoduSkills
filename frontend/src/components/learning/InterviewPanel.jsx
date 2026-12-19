import { Suspense, useMemo, useState } from 'react'
import { ChevronDown, ChevronsDownUp, ChevronsUpDown, Search, Star } from 'lucide-react'

import CodeBlock from './CodeBlock'

export default function InterviewPanel({ questions }) {
  const [query, setQuery] = useState('')
  const [difficulty, setDifficulty] = useState('ALL')
  const [importantOnly, setImportantOnly] = useState(false)
  const [openIds, setOpenIds] = useState(new Set())
  const filtered = useMemo(() => questions.filter((question) => {
    const haystack = `${question.question} ${question.short_answer} ${question.detailed_answer || ''}`.toLowerCase()
    return (!query || haystack.includes(query.toLowerCase()))
      && (difficulty === 'ALL' || question.difficulty === difficulty)
      && (!importantOnly || question.is_important)
  }), [questions, query, difficulty, importantOnly])

  function toggle(id) {
    setOpenIds((current) => {
      const next = new Set(current)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  return (
    <div className="learning-resource-panel">
      <div className="resource-panel-heading"><div><span className="eyebrow">INTERVIEW PREPARATION</span><h2>Interview Q&amp;A</h2><p>Search, filter, and expand answers to test your understanding.</p></div><span>{filtered.length} questions</span></div>
      <div className="resource-toolbar">
        <label className="resource-search"><Search size={16} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search interview questions" /></label>
        <select value={difficulty} onChange={(event) => setDifficulty(event.target.value)} aria-label="Filter interview difficulty"><option value="ALL">All levels</option><option value="BEGINNER">Beginner</option><option value="INTERMEDIATE">Intermediate</option><option value="ADVANCED">Advanced</option></select>
        <label className="resource-check"><input type="checkbox" checked={importantOnly} onChange={(event) => setImportantOnly(event.target.checked)} /> Important only</label>
        <button type="button" className="text-link" onClick={() => setOpenIds(new Set(filtered.map((item) => item.id)))}><ChevronsUpDown size={15} /> Expand all</button>
        <button type="button" className="text-link" onClick={() => setOpenIds(new Set())}><ChevronsDownUp size={15} /> Collapse all</button>
      </div>
      {filtered.length ? <div className="interview-card-list">{filtered.map((question, index) => {
        const open = openIds.has(question.id)
        return (
          <article className={`premium-interview-card ${open ? 'open' : ''}`} key={question.id}>
            <button type="button" className="premium-interview-trigger" aria-expanded={open} onClick={() => toggle(question.id)}>
              <span className="interview-number">{String(index + 1).padStart(2, '0')}</span>
              <span className="interview-question-copy"><strong>{question.question}</strong><span><i className={`difficulty-${question.difficulty.toLowerCase()}`}>{question.difficulty}</i>{question.question_type?.replaceAll('_', ' ')}{question.is_important && <b><Star size={12} /> Important</b>}</span></span>
              <ChevronDown size={18} />
            </button>
            {open && <div className="premium-interview-answer"><span className="eyebrow">SHORT ANSWER</span><p>{question.short_answer}</p>{question.detailed_answer && <><span className="eyebrow">DETAILED EXPLANATION</span><p>{question.detailed_answer}</p></>}{question.code_example && <Suspense fallback={<div className="code-example-loading">Loading code…</div>}><CodeBlock code={question.code_example} label="interview-example.py" /></Suspense>}{question.expected_output && <div className="lesson-output"><span>EXPECTED OUTPUT</span><code>{question.expected_output}</code></div>}{question.explanation && <div className="resource-explanation"><strong>Why this matters</strong><p>{question.explanation}</p></div>}</div>}
          </article>
        )
      })}</div> : <div className="learning-empty-panel"><Search size={24} /><h2>No matching questions</h2><p>Try another search or filter.</p></div>}
    </div>
  )
}
