export default function QuestionNavigator({ questions, answers, currentIndex, onSelect }) {
  return (
    <nav className="question-navigator" aria-label="Assessment question navigation">
      {questions.map((question, index) => {
        const answered = Boolean(answers[question.id])
        const current = index === currentIndex
        return (
          <button
            type="button"
            className={`question-nav-item ${current ? 'current' : ''} ${answered ? 'answered' : ''}`}
            key={question.id}
            aria-label={`Question ${index + 1}${answered ? ', answered' : ', unanswered'}`}
            aria-current={current ? 'step' : undefined}
            onClick={() => onSelect(index)}
          >
            {index + 1}
          </button>
        )
      })}
    </nav>
  )
}
