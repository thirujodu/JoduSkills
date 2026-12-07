import { useMemo, useState } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import InterviewQuestionCard from './InterviewQuestionCard'
import InterviewQuestionFilters from './InterviewQuestionFilters'

const PAGE_SIZE = 5

export default function InterviewQuestionsPanel({ topic, questions }) {
  const [page, setPage] = useState(1)
  const [filters, setFilters] = useState({
    search: '',
    difficulty: 'all',
    questionType: 'all',
    importantOnly: false,
  })
  const filteredQuestions = useMemo(() => {
    const searchTerm = filters.search.trim().toLowerCase()
    return questions.filter((question) => {
      const matchesSearch = !searchTerm || `${question.question} ${question.answer} ${question.detailedAnswer || ''}`.toLowerCase().includes(searchTerm)
      const matchesDifficulty = filters.difficulty === 'all' || question.difficulty === filters.difficulty
      const matchesType = filters.questionType === 'all' || question.questionType === filters.questionType
      const matchesImportance = !filters.importantOnly || question.isImportant
      return matchesSearch && matchesDifficulty && matchesType && matchesImportance
    })
  }, [filters, questions])
  const pageCount = Math.max(1, Math.ceil(filteredQuestions.length / PAGE_SIZE))
  const visibleQuestions = filteredQuestions.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)

  function changeFilter(name, value) {
    setPage(1)
    setFilters((current) => ({ ...current, [name]: value }))
  }

  return (
    <div className="interview-panel topic-section" id="interview-questions">
      <div className="interview-panel-heading">
        <div>
          <span className="eyebrow">INTERVIEW PREPARATION · DEMO DATA</span>
          <h2>{topic.title}</h2>
          <p>These sample questions are bundled with the frontend. The Django question API is not connected yet.</p>
        </div>
        <span className="interview-total">{questions.length} {questions.length === 1 ? 'question' : 'questions'}</span>
      </div>
      <InterviewQuestionFilters {...filters} onChange={changeFilter} />
      <p className="interview-results-count" aria-live="polite">Showing {filteredQuestions.length} of {questions.length} questions</p>
      {filteredQuestions.length ? <>
        <div className="interview-question-list">
          {visibleQuestions.map((question, index) => <InterviewQuestionCard question={question} index={(page - 1) * PAGE_SIZE + index} key={question.question} />)}
        </div>
        <nav className="interview-pagination" aria-label="Interview questions pages">
          <button type="button" className="button button-outline" onClick={() => setPage((current) => Math.max(1, current - 1))} disabled={page === 1}><ChevronLeft size={15} /> Previous page</button>
          <span aria-live="polite">Page {page} of {pageCount}</span>
          <button type="button" className="button button-outline" onClick={() => setPage((current) => Math.min(pageCount, current + 1))} disabled={page === pageCount}>Next page <ChevronRight size={15} /></button>
        </nav>
      </> : <div className="interview-empty-state">
        <h3>No matching questions</h3>
        <p>Try changing the search text or filters.</p>
        <button type="button" className="text-link" onClick={() => { setPage(1); setFilters({ search: '', difficulty: 'all', questionType: 'all', importantOnly: false }) }}>Clear filters</button>
      </div>}
    </div>
  )
}
