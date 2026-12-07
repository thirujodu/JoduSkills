import { useState } from 'react'
import { Check, ChevronLeft, ChevronRight, Send } from 'lucide-react'
import AttemptHistory from './AttemptHistory'
import AssessmentResult from './AssessmentResult'
import QuestionNavigator from './QuestionNavigator'

const EMPTY_SESSION = {
  answers: {},
  currentQuestionIndex: 0,
  result: null,
  attemptHistory: [],
}

function calculateResult(assessment, questions, answers) {
  const totalMarks = questions.reduce((total, question) => total + question.marks, 0)
  const obtainedMarks = questions.reduce(
    (total, question) => total + (answers[question.id] === question.correctOptionId ? question.marks : 0),
    0,
  )
  const correctAnswers = questions.filter((question) => answers[question.id] === question.correctOptionId).length
  const percentage = totalMarks ? Math.round((obtainedMarks / totalMarks) * 100) : 0
  return {
    answers,
    correctAnswers,
    incorrectAnswers: questions.length - correctAnswers,
    totalMarks,
    obtainedMarks,
    percentage,
    isPassed: percentage >= assessment.passingPercentage,
  }
}

export default function AssessmentQuiz({ topic, assessment, session = EMPTY_SESSION, onSessionChange, onContinue, onPass, topicCompleted, nextTopic, courseSlug }) {
  const [confirmingSubmission, setConfirmingSubmission] = useState(false)
  const questions = assessment.questions
  const safeIndex = Math.min(session.currentQuestionIndex || 0, questions.length - 1)
  const currentQuestion = questions[safeIndex]
  const answeredCount = questions.filter((question) => Boolean(session.answers[question.id])).length
  const unansweredCount = questions.length - answeredCount
  const allAnswered = unansweredCount === 0
  const result = session.result

  function updateSession(updater) {
    onSessionChange?.((current) => updater(current || EMPTY_SESSION))
  }

  function selectAnswer(optionId) {
    if (result) return
    updateSession((current) => ({
      ...current,
      answers: { ...current.answers, [currentQuestion.id]: optionId },
    }))
  }

  function submitAssessment() {
    if (!allAnswered || result) return
    const evaluated = calculateResult(assessment, questions, session.answers)
    updateSession((current) => {
      if (current.result) return current
      const attempt = {
        attemptNumber: current.attemptHistory.length + 1,
        percentage: evaluated.percentage,
        isPassed: evaluated.isPassed,
      }
      return {
        ...current,
        result: evaluated,
        attemptHistory: [...current.attemptHistory, attempt],
      }
    })
    if (evaluated.isPassed) onPass?.(topic.slug)
    setConfirmingSubmission(false)
  }

  function retryAssessment() {
    updateSession((current) => ({
      ...current,
      answers: {},
      currentQuestionIndex: 0,
      result: null,
    }))
  }

  if (!questions.length) {
    return <p className="assessment-empty" role="status">No questions are available in this demo assessment.</p>
  }

  return (
    <section className="assessment-card topic-section" id="chapter-quiz" aria-labelledby="assessment-title">
      <div className="assessment-demo-banner"><span>DEMO ASSESSMENT</span><p>A passing preview unlocks at most the next sample topic in this browser; this is not official completion.</p></div>
      <header className="assessment-header">
        <div>
          <span className="eyebrow">TOPIC ASSESSMENT</span>
          <h2 id="assessment-title">{assessment.title}</h2>
          <p>{topic.title}</p>
        </div>
        <div className="assessment-passing"><strong>{assessment.passingPercentage}%</strong><span>passing score</span></div>
      </header>

      {!result ? (
        <>
          <div className="assessment-progress-summary">
            <span>{questions.length} questions</span>
            <span>{answeredCount} answered</span>
            <span>{unansweredCount} unanswered</span>
          </div>
          <div className="assessment-progress-track" role="progressbar" aria-label="Assessment progress" aria-valuenow={answeredCount} aria-valuemin="0" aria-valuemax={questions.length}>
            <span style={{ width: `${(answeredCount / questions.length) * 100}%` }} />
          </div>
          <QuestionNavigator
            questions={questions}
            answers={session.answers}
            currentIndex={safeIndex}
            onSelect={(index) => updateSession((current) => ({ ...current, currentQuestionIndex: index }))}
          />
          <div className="assessment-question">
            <span className="eyebrow">QUESTION {safeIndex + 1} OF {questions.length} · {currentQuestion.marks} {currentQuestion.marks === 1 ? 'MARK' : 'MARKS'}</span>
            <h3>{currentQuestion.questionText}</h3>
            {currentQuestion.codeSnippet && <pre className="assessment-code"><code>{currentQuestion.codeSnippet}</code></pre>}
            <fieldset disabled={Boolean(result)}>
              <legend>Select one answer</legend>
              {currentQuestion.options.map((option) => (
                <label className="quiz-option" key={option.id}>
                  <input
                    type="radio"
                    name={`assessment-${currentQuestion.id}`}
                    value={option.id}
                    checked={session.answers[currentQuestion.id] === option.id}
                    onChange={() => selectAnswer(option.id)}
                  />
                  <span>{option.text}</span>
                </label>
              ))}
            </fieldset>
          </div>
          <div className="assessment-question-actions">
            <button type="button" className="button button-outline" onClick={() => updateSession((current) => ({ ...current, currentQuestionIndex: safeIndex - 1 }))} disabled={safeIndex === 0}><ChevronLeft size={16} /> Previous</button>
            {safeIndex < questions.length - 1
              ? <button type="button" className="button button-primary" onClick={() => updateSession((current) => ({ ...current, currentQuestionIndex: safeIndex + 1 }))}>Next question <ChevronRight size={16} /></button>
              : <button type="button" className="button button-primary" onClick={() => setConfirmingSubmission(true)} disabled={!allAnswered}><Send size={15} /> Submit assessment</button>}
          </div>
          {!allAnswered && <p className="assessment-submit-hint" role="status">Answer all {questions.length} questions to submit.</p>}
        </>
      ) : (
        <AssessmentResult
          assessment={assessment}
          questions={questions}
          result={result}
          topicCompleted={topicCompleted}
          nextTopic={nextTopic}
          courseSlug={courseSlug}
          onRetry={retryAssessment}
          onContinue={onContinue}
        />
      )}
      <AttemptHistory attempts={session.attemptHistory} />

      {confirmingSubmission && <div className="assessment-confirm-backdrop">
        <section className="assessment-confirm" role="alertdialog" aria-modal="true" aria-labelledby="assessment-confirm-title" aria-describedby="assessment-confirm-description">
          <span className="eyebrow">FINAL CHECK</span>
          <h3 id="assessment-confirm-title">Submit this assessment?</h3>
          <p id="assessment-confirm-description">You have answered all {questions.length} questions. Your demo result will be shown after submission.</p>
          <div>
            <button type="button" className="button button-outline" onClick={() => setConfirmingSubmission(false)}>Review answers</button>
            <button type="button" className="button button-primary" onClick={submitAssessment}><Check size={15} /> Confirm submission</button>
          </div>
        </section>
      </div>}
    </section>
  )
}
