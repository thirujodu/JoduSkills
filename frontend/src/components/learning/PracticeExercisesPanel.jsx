import { useState } from 'react'
import { Eye, EyeOff, Lightbulb, TerminalSquare } from 'lucide-react'
import CodeBlock from './CodeBlock'

function ExerciseCard({ exercise, index }) {
  const [showHint, setShowHint] = useState(false)
  const [showSolution, setShowSolution] = useState(false)
  const hints = Array.isArray(exercise.hints) ? exercise.hints : []
  return (
    <article className="practice-challenge-card">
      <div className="resource-card-topline"><span>CHALLENGE {String(index + 1).padStart(2, '0')}</span><span className={`difficulty-pill difficulty-${exercise.difficulty.toLowerCase()}`}>{exercise.difficulty}</span></div>
      <h3>{exercise.title}</h3>
      <p className="challenge-statement">{exercise.problem_statement}</p>
      {exercise.requirements?.length > 0 && <div className="challenge-requirements"><strong>Requirements</strong><ul>{exercise.requirements.map((item, itemIndex) => <li key={`${item}-${itemIndex}`}>{String(item)}</li>)}</ul></div>}
      <div className="challenge-io">
        {exercise.sample_input && <div><span>SAMPLE INPUT</span><code>{exercise.sample_input}</code></div>}
        {exercise.expected_output && <div><span><TerminalSquare size={14} /> EXPECTED OUTPUT</span><code>{exercise.expected_output}</code></div>}
      </div>
      <div className="challenge-actions">
        {hints.length > 0 && <button type="button" className="button button-outline" onClick={() => setShowHint((value) => !value)}><Lightbulb size={16} />{showHint ? 'Hide hint' : 'Show hint'}</button>}
        {exercise.solution_code && <button type="button" className="button button-primary" onClick={() => setShowSolution((value) => !value)}>{showSolution ? <EyeOff size={16} /> : <Eye size={16} />}{showSolution ? 'Hide solution' : 'Reveal solution'}</button>}
      </div>
      {showHint && <div className="challenge-hint"><strong>Hint</strong>{hints.map((hint, hintIndex) => <p key={`${hint}-${hintIndex}`}>{String(hint)}</p>)}</div>}
      {showSolution && <div className="challenge-solution"><span className="eyebrow">REFERENCE SOLUTION</span><CodeBlock code={exercise.solution_code} language={exercise.programming_language || 'text'} label="solution.txt" />{exercise.solution_explanation && <p>{exercise.solution_explanation}</p>}</div>}
    </article>
  )
}

export default function PracticeExercisesPanel({ exercises }) {
  if (!exercises.length) return <div className="learning-empty-panel"><TerminalSquare size={24} /><h2>No practice challenges yet</h2><p>Published exercises for this lesson will appear here.</p></div>
  return <div className="learning-resource-panel"><div className="resource-panel-heading"><div><span className="eyebrow">PRACTICE WITH PURPOSE</span><h2>Practice exercises</h2><p>Read the challenge, plan your approach, then compare your solution.</p></div><span>{exercises.length} challenges</span></div><div className="practice-challenge-list">{exercises.map((exercise, index) => <ExerciseCard exercise={exercise} index={index} key={exercise.id} />)}</div></div>
}
