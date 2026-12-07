const difficulties = ['beginner', 'intermediate', 'advanced']
const questionTypes = ['conceptual', 'practical', 'coding', 'scenario_based', 'output_based']

export default function InterviewQuestionFilters({ search, difficulty, questionType, importantOnly, onChange }) {
  return (
    <div className="interview-filters" aria-label="Interview question filters">
      <label className="interview-search">
        <span>Search questions</span>
        <input type="search" value={search} onChange={(event) => onChange('search', event.target.value)} placeholder="Search this topic" />
      </label>
      <label>
        <span>Difficulty</span>
        <select value={difficulty} onChange={(event) => onChange('difficulty', event.target.value)}>
          <option value="all">All levels</option>
          {difficulties.map((level) => <option value={level} key={level}>{level.replace('_', ' ')}</option>)}
        </select>
      </label>
      <label>
        <span>Question type</span>
        <select value={questionType} onChange={(event) => onChange('questionType', event.target.value)}>
          <option value="all">All types</option>
          {questionTypes.map((type) => <option value={type} key={type}>{type.replaceAll('_', ' ')}</option>)}
        </select>
      </label>
      <label className="important-filter">
        <input type="checkbox" checked={importantOnly} onChange={(event) => onChange('importantOnly', event.target.checked)} />
        Important only
      </label>
    </div>
  )
}
