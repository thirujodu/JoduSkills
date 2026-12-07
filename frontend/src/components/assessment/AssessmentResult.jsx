import { CheckCircle2, CircleX } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function AssessmentResult({
  assessment,
  questions,
  result,
  topicCompleted,
  nextTopic,
  courseSlug,
  onRetry,
  onContinue,
}) {
  return (
    <div className="assessment-result">
      <header className={`assessment-result-heading ${result.isPassed ? 'passed' : 'failed'}`}>
        <div className="assessment-result-icon">{result.isPassed ? <CheckCircle2 size={24} /> : <CircleX size={24} />}</div>
        <div>
          <span className="eyebrow">{result.isPassed ? 'DEMO RESULT · PASS' : 'DEMO RESULT · FAIL'}</span>
          <h3>{result.isPassed ? nextTopic ? 'Demo topic unlocked' : 'Sample course complete' : 'Retry required'}</h3>
          <p>{result.isPassed
            ? topicCompleted
              ? 'This topic was already complete in your local preview; this attempt does not change that progress.'
              : nextTopic
              ? 'Your local preview score meets the displayed threshold.'
              : 'You passed the final sample assessment. Demo progress is stored only in this browser.'
            : topicCompleted
              ? 'Your earlier demo completion remains recorded; this retry does not remove previously unlocked topics.'
              : 'Review the explanations and retry this sample assessment.'}</p>
        </div>
      </header>

      <div className="assessment-score-grid" aria-label="Assessment score summary">
        <div><strong>{result.correctAnswers}</strong><span>Correct</span></div>
        <div><strong>{result.incorrectAnswers}</strong><span>Incorrect</span></div>
        <div><strong>{result.obtainedMarks} / {result.totalMarks}</strong><span>Marks</span></div>
        <div><strong>{result.percentage}%</strong><span>Score</span></div>
      </div>

      <p className="assessment-trust-note">
        {result.isPassed
          ? topicCompleted
            ? 'This local retry does not change your earlier browser-only demo progress. The backend determines official results and completion.'
            : nextTopic
            ? 'This passing demo result unlocks the next sample topic in this browser only. It is not an official or backend-verified completion.'
            : 'This frontend-only demo result is not backend-verified or an official course completion.'
          : topicCompleted
            ? 'This retry does not change your earlier browser-only demo progress. Official completion is determined by the backend.'
            : 'The next topic remains locked until this demo assessment is passed. The result is not official or backend-verified.'}
      </p>

      <section className="assessment-review" aria-label="Answer explanations">
        <h3>Answer review</h3>
        {questions.map((question, index) => {
          const chosenOption = question.options.find((option) => option.id === result.answers[question.id])
          const correctOption = question.options.find((option) => option.id === question.correctOptionId)
          const answerCorrect = result.answers[question.id] === question.correctOptionId
          return (
            <article className={`assessment-review-item ${answerCorrect ? 'correct' : 'incorrect'}`} key={question.id}>
              <span className="eyebrow">QUESTION {index + 1} · {answerCorrect ? 'CORRECT' : 'INCORRECT'}</span>
              <h4>{question.questionText}</h4>
              <p><strong>Your answer:</strong> {chosenOption?.text}</p>
              {!answerCorrect && <p><strong>Correct answer:</strong> {correctOption?.text}</p>}
              <p className="assessment-explanation">{question.explanation}</p>
            </article>
          )
        })}
      </section>

      <div className="assessment-result-actions">
        {result.isPassed && nextTopic && <button type="button" className="button button-primary" onClick={onContinue}>Continue to next topic</button>}
        {result.isPassed && !nextTopic && <Link className="button button-primary" to={`/courses/${courseSlug}`}>Return to course</Link>}
        <button type="button" className="button button-outline" onClick={onRetry}>Retry assessment</button>
      </div>
      <p className="practice-demo-note">Demo assessment · {assessment.passingPercentage}% is the sample passing threshold.</p>
    </div>
  )
}
