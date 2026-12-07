import { lazy, Suspense, useState } from 'react'
import { Check, Clipboard, Star } from 'lucide-react'

const CodeBlock = lazy(() => import('../learning/CodeBlock'))

export default function InterviewQuestionCard({ question, index }) {
  const [copyMessage, setCopyMessage] = useState('')
  const answer = question.detailedAnswer || question.answer

  async function copyAnswer() {
    try {
      await navigator.clipboard.writeText(answer)
      setCopyMessage('Answer copied.')
    } catch {
      setCopyMessage('Clipboard access is unavailable. Select the answer to copy it manually.')
    }
  }

  return (
    <article className="interview-question-card">
      <div className="interview-question-meta">
        <span className="interview-question-number">QUESTION {index + 1}</span>
        <span className={`difficulty-pill difficulty-${question.difficulty}`}>{question.difficulty}</span>
        <span className="question-type-pill">{question.questionType.replaceAll('_', ' ')}</span>
        {question.isImportant && <span className="important-pill"><Star size={12} /> Important</span>}
      </div>
      <details>
        <summary>{question.question}<span>Show answer</span></summary>
        <div className="interview-answer-body">
          <div className="answer-toolbar">
            <span className="eyebrow">ANSWER</span>
            <button type="button" className="text-link" onClick={copyAnswer}>{copyMessage === 'Answer copied.' ? <Check size={14} /> : <Clipboard size={14} />}{copyMessage === 'Answer copied.' ? 'Copied' : 'Copy answer'}</button>
          </div>
          <p>{question.answer}</p>
          {question.detailedAnswer && <div className="detailed-explanation"><strong>Detailed explanation</strong><p>{question.detailedAnswer}</p></div>}
          {question.codeExample && <Suspense fallback={<div className="code-example-loading" role="status">Loading code example…</div>}><CodeBlock code={question.codeExample} label="interview-example.py" /></Suspense>}
          {question.expectedOutput && <div className="output-box"><span>EXPECTED OUTPUT</span><code>{question.expectedOutput}</code></div>}
          {question.explanation && <p className="interview-explanation"><strong>Why it works</strong><br />{question.explanation}</p>}
          {copyMessage && <p className="copy-answer-status" role="status">{copyMessage}</p>}
        </div>
      </details>
    </article>
  )
}
