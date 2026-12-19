import { useState } from 'react'
import { Check, CheckCircle2, ChevronLeft, ChevronRight, RotateCcw, Send, Trophy } from 'lucide-react'

function OptionCard({ option, selected, onSelect, name }) {
  return (
    <label className={`assessment-option-card ${selected ? 'selected' : ''}`}>
      <input type="radio" name={name} checked={selected} onChange={() => onSelect(option.option_id)} />
      <span className="assessment-option-marker">{selected ? <Check size={15} /> : String.fromCharCode(65 + option.index)}</span>
      <span>{option.option_text}</span>
    </label>
  )
}

export default function AssessmentPanel({
  assessments,
  attempt,
  answers,
  questionIndex,
  result,
  guestMode,
  error,
  onStart,
  onAnswer,
  onQuestionChange,
  onSubmit,
  onRetry,
}) {
  const [selectedAssessmentId, setSelectedAssessmentId] = useState(assessments[0]?.id || null)
  const selectedAssessment = assessments.find((item) => item.id === selectedAssessmentId) || assessments[0]
  const questions = attempt?.questions || []
  const currentQuestion = questions[questionIndex]
  const answeredCount = questions.filter((question) => answers[question.question_id]).length
  const progress = questions.length ? (answeredCount / questions.length) * 100 : 0

  if (!assessments.length) return <div className="learning-empty-panel"><Trophy size={24} /><h2>No published assessment</h2><p>This lesson does not currently have a published assessment.</p></div>

  if (result) {
    return (
      <section className={`assessment-result-panel ${result.is_passed ? 'passed' : 'failed'}`}>
        <div className="assessment-result-hero">
          <span className="assessment-result-icon">{result.is_passed ? <Trophy size={28} /> : <RotateCcw size={28} />}</span>
          <div><span className="eyebrow">{guestMode ? 'GUEST PRACTICE RESULT' : 'VERIFIED ASSESSMENT RESULT'}</span><h2>{result.is_passed ? 'Excellent work!' : 'Keep practicing'}</h2><p>{result.is_passed ? 'You met the required score.' : 'Review the explanations and retry when you are ready.'}</p></div>
        </div>
        <div className="assessment-score-grid">
          <div><strong>{result.percentage}%</strong><span>Score</span></div>
          <div><strong>{result.correct_answers}</strong><span>Correct</span></div>
          <div><strong>{result.incorrect_answers}</strong><span>Incorrect</span></div>
          <div><strong>{result.passing_percentage}%</strong><span>Required</span></div>
        </div>
        {guestMode && <p className="assessment-disclaimer">This is browser-local practice and does not affect official course completion or internship eligibility.</p>}
        <div className="assessment-answer-review">
          <h3>Answer review</h3>
          {result.question_results?.map((item, index) => {
            const question = attempt.questions.find((candidate) => candidate.question_id === item.question_id)
            const correctOption = question?.options.find((option) => option.option_id === item.correct_option_id)
            return (
              <article className={`assessment-review-card ${item.is_correct ? 'correct' : 'incorrect'}`} key={item.question_id}>
                <div><span>QUESTION {index + 1}</span><strong>{item.is_correct ? 'Correct' : 'Incorrect'}</strong></div>
                <h4>{item.question_text}</h4>
                {!item.is_correct && <p><b>Correct answer:</b> {correctOption?.option_text}</p>}
                {item.explanation && <p className="assessment-explanation">{item.explanation}</p>}
              </article>
            )
          })}
        </div>
        <button type="button" className="button button-primary" onClick={onRetry}><RotateCcw size={16} /> Retry assessment</button>
      </section>
    )
  }

  if (!attempt) {
    return (
      <section className="assessment-intro-panel">
        <div className="assessment-intro-icon"><Trophy size={28} /></div>
        <span className="eyebrow">{guestMode ? 'GUEST PRACTICE' : 'VERIFIED ASSESSMENT'}</span>
        <h2>{selectedAssessment.title}</h2>
        <p>{selectedAssessment.description || 'Check your understanding with this published assessment.'}</p>
        {assessments.length > 1 && <label className="assessment-selector">Assessment<select value={selectedAssessmentId || ''} onChange={(event) => setSelectedAssessmentId(Number(event.target.value))}>{assessments.map((item) => <option value={item.id} key={item.id}>{item.title}</option>)}</select></label>}
        <div className="assessment-meta-grid"><div><strong>{selectedAssessment.passing_percentage}%</strong><span>Passing score</span></div><div><strong>{selectedAssessment.time_limit_minutes || 'No limit'}</strong><span>Time limit</span></div><div><strong>{selectedAssessment.max_attempts || 'Unlimited'}</strong><span>Attempts</span></div></div>
        <button type="button" className="button button-primary" onClick={() => onStart(selectedAssessment)}><Send size={16} /> {guestMode ? 'Start guest practice' : 'Start assessment'}</button>
        {error && <p className="field-error" role="alert">{error}</p>}
      </section>
    )
  }

  return (
    <section className="assessment-live-panel">
      <div className="assessment-live-header"><div><span className="eyebrow">{guestMode ? 'GUEST PRACTICE' : 'ASSESSMENT IN PROGRESS'}</span><h2>{attempt.assessment_title}</h2></div><span>{answeredCount}/{questions.length} answered</span></div>
      <div className="assessment-progress-track" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow={progress}><span style={{ width: `${progress}%` }} /></div>
      <nav className="assessment-question-nav" aria-label="Assessment questions">{questions.map((question, index) => <button type="button" key={question.question_id} className={`${index === questionIndex ? 'active' : ''} ${answers[question.question_id] ? 'answered' : ''}`} aria-current={index === questionIndex ? 'step' : undefined} onClick={() => onQuestionChange(index)}>{index + 1}</button>)}</nav>
      <div className="assessment-question-card">
        <span className="eyebrow">QUESTION {questionIndex + 1} OF {questions.length} · {currentQuestion.marks} {currentQuestion.marks === 1 ? 'MARK' : 'MARKS'}</span>
        <h3>{currentQuestion.question_text}</h3>
        {currentQuestion.code_snippet && <pre className="assessment-code"><code>{currentQuestion.code_snippet}</code></pre>}
        <fieldset><legend>Choose one answer</legend>{currentQuestion.options.map((option, index) => <OptionCard option={{ ...option, index }} selected={answers[currentQuestion.question_id] === option.option_id} onSelect={(optionId) => onAnswer(currentQuestion.question_id, optionId)} name={`question-${currentQuestion.question_id}`} key={option.option_id} />)}</fieldset>
      </div>
      <div className="assessment-navigation"><button type="button" className="button button-outline" disabled={questionIndex === 0} onClick={() => onQuestionChange(questionIndex - 1)}><ChevronLeft size={16} /> Previous</button>{questionIndex < questions.length - 1 ? <button type="button" className="button button-primary" onClick={() => onQuestionChange(questionIndex + 1)}>Next question <ChevronRight size={16} /></button> : <button type="button" className="button button-primary" disabled={answeredCount !== questions.length} onClick={onSubmit}><CheckCircle2 size={16} /> Submit assessment</button>}</div>
      {answeredCount !== questions.length && <p className="assessment-submit-hint">Answer every question to submit.</p>}
      {error && <p className="field-error" role="alert">{error}</p>}
    </section>
  )
}
