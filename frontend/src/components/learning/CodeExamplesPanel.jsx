import { Suspense } from 'react'
import { Code2, TerminalSquare } from 'lucide-react'

import CodeBlock from './CodeBlock'

export default function CodeExamplesPanel({ examples }) {
  if (!examples.length) return <div className="learning-empty-panel"><Code2 size={24} /><h2>No code examples yet</h2><p>Published examples for this lesson will appear here.</p></div>
  return (
    <div className="learning-resource-panel">
      <div className="resource-panel-heading"><div><span className="eyebrow">HANDS-ON CODING</span><h2>Code examples</h2><p>Study each stored example and compare it with the expected output.</p></div><span>{examples.length} examples</span></div>
      <div className="code-example-list">{examples.map((item, index) => (
        <article className="code-example-card" key={item.id}>
          <div className="resource-card-topline"><span>EXAMPLE {String(index + 1).padStart(2, '0')}</span><span className="difficulty-pill">{item.difficulty}</span></div>
          <h3>{item.title}</h3>
          {item.description && <p>{item.description}</p>}
          <Suspense fallback={<div className="code-example-loading">Loading code…</div>}><CodeBlock code={item.source_code} language={item.programming_language || 'text'} label={`${item.programming_language || 'code'}.${item.programming_language === 'Python' ? 'py' : 'txt'}`} /></Suspense>
          {item.explanation && <p className="resource-explanation">{item.explanation}</p>}
          {item.expected_output && <div className="lesson-output"><span><TerminalSquare size={14} /> EXPECTED OUTPUT</span><code>{item.expected_output}</code></div>}
        </article>
      ))}</div>
    </div>
  )
}
